import os
import json
import re
import time
from typing import Dict, Any, Optional
from groq import Groq

from .utils import load_settings, load_resume, setup_logger
from .db import get_unscored_jobs, update_job_score

logger = setup_logger("ranker")


def get_groq_client() -> Optional[Groq]:
    """Get initialized Groq client using user-configured settings.llm.api_key or GROQ_API_KEY env var."""
    api_key = ""
    try:
        settings = load_settings()
        api_key = str(settings.get("llm", {}).get("api_key", "") or "").strip()
    except Exception:
        api_key = ""
    if not api_key:
        api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        logger.error("GROQ_API_KEY is not set. Add it in Workspace Settings or your .env file.")
        return None
    return Groq(api_key=api_key)


def parse_json_from_response(raw_text: str) -> Dict[str, Any]:
    """Extract JSON object from LLM response even if wrapped in markdown, with regex fallback."""
    text = raw_text.strip()
    # Remove markdown code block if present
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        text = match.group(1)
    else:
        # Match outermost curly braces
        match_braces = re.search(r"(\{.*\})", text, re.DOTALL)
        if match_braces:
            text = match_braces.group(1)

    try:
        return json.loads(text)
    except Exception:
        # Fallback regex extraction if JSON parser fails on minor syntax discrepancies
        score_match = re.search(r'"score"\s*:\s*"?(\d{1,3})"?', raw_text)
        just_match = re.search(r'"justification"\s*:\s*"([^"\\]*(?:\\.[^"\\]*)*)"', raw_text)
        if score_match:
            return {
                "score": int(score_match.group(1)),
                "justification": just_match.group(1) if just_match else "Evaluated by Groq LLM"
            }
        raise


def extract_score_int(val: Any) -> int:
    """Safely cast raw score value to validated 0-100 integer."""
    if isinstance(val, (int, float)):
        return max(0, min(100, int(round(val))))
    if isinstance(val, str):
        val_clean = val.strip()
        m = re.search(r"\b(\d{1,3})\b", val_clean)
        if m:
            return max(0, min(100, int(m.group(1))))
    return 50



def score_job_fit(
    client: Groq, 
    resume_text: str, 
    job: Dict[str, Any], 
    model: str = "openai/gpt-oss-120b",
    settings: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Query Groq LLM to compute a 0-100 relevance score and justification.
    Candidate target roles, skills, and reviewed preferences are enforced with highest priority.
    """
    if settings is None:
        settings = load_settings()

    cand = settings.get("candidate", {})
    target_roles = cand.get("target_roles") or settings.get("filters", {}).get("target_domains") or [
        "Data Scientist", "GenAI Engineer", "Machine Learning Engineer", "AI Engineer"
    ]
    cand_skills = cand.get("skills", [])
    preferred_locations = cand.get("preferred_locations") or settings.get("search", {}).get("locations") or ["Remote"]
    locs_str = ", ".join(preferred_locations)
    roles_str = ", ".join(target_roles)
    skills_str = ", ".join(cand_skills) if cand_skills else "Technical skills in resume"

    job_summary = f"""
Job Title: {job.get('title', 'N/A')}
Company: {job.get('company', 'N/A')}
Location: {job.get('location', 'N/A')}
Experience Required: {job.get('experience', 'N/A')}
Key Skills: {job.get('skills', 'N/A')}
Description/Summary: {job.get('description', 'N/A')}
"""

    system_prompt = (
        "You are an expert technical recruiter and resume evaluator. "
        "Your task is to evaluate the match between a candidate's resume and a job posting on a scale of 0 to 100.\n\n"
        f"PRIORITY 1 - Candidate Target Roles & Domains (Highest Priority):\n{roles_str}\n\n"
        f"PRIORITY 2 - Candidate Technical Skills:\n{skills_str}\n\n"
        f"PREFERRED LOCATIONS: {locs_str}\n\n"
        "Rules:\n"
        "- The candidate accepts experience ranges that include their background (do NOT penalize jobs for experience level).\n"
        "- Any job in the candidate's preferred locations (including Bengaluru, Chennai, Pune, Mumbai, or Remote) earns FULL location points; "
        "if Remote/WFH, award a small +5 bonus (capped at 100). Do NOT heavily penalize on-site/hybrid jobs in preferred cities.\n"
        f"- CRITICAL DOMAIN RULE: If the job does NOT belong to or align with the candidate target roles ({roles_str}), "
        "you MUST score it under 40.\n\n"
        "Evaluation Weights:\n"
        "1. Candidate Target Role alignment (Highest Priority) (45% weight)\n"
        "2. Technical skills match against candidate resume (45% weight)\n"
        "3. Preferred location / Remote match (10% weight, +5 bonus for Remote)\n\n"
        "You MUST respond ONLY with a JSON object in this exact schema, with no preamble or additional text:\n"
        "{\n"
        '  "score": <integer from 0 to 100>,\n'
        '  "justification": "<one concise sentence explaining the score>"\n'
        "}"
    )

    user_prompt = f"Candidate Resume:\n{resume_text}\n\nJob Posting:\n{job_summary}"

    active_model = model
    fallback_models = [model, "llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
    # Deduplicate preserving order
    fallback_models = list(dict.fromkeys(m for m in fallback_models if m))

    for attempt in range(1, 4):
        try:
            create_kwargs: Dict[str, Any] = {
                "model": active_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0.1,
                # Reasoning models (e.g. gpt-oss-120b) consume tokens for internal thinking
                "max_tokens": 1500 if "gpt-oss" in active_model else 400,
            }
            if "llama" in active_model:
                create_kwargs["response_format"] = {"type": "json_object"}
            response = client.chat.completions.create(**create_kwargs)
            content = (response.choices[0].message.content or "").strip()
            if not content:
                raise ValueError(f"Empty response content from {active_model}")
            parsed = parse_json_from_response(content)
            score = extract_score_int(parsed.get("score", 0))
            justification = str(parsed.get("justification", "")).strip() or "Evaluated by Groq LLM"
            return {"score": score, "justification": justification}

        except Exception as e:
            err_str = str(e)
            logger.warning(f"Attempt {attempt} failed to score job {job.get('id')} using {active_model}: {e}")
            # Switch to fallback model on rate limit OR empty/parse failure
            if ("429" in err_str or "rate_limit" in err_str.lower()
                    or "Empty response" in err_str or "Expecting value" in err_str
                    or "decommissioned" in err_str.lower() or "not found" in err_str.lower()):
                for fb in fallback_models:
                    if fb != active_model:
                        active_model = fb
                        logger.info(f"Switching to fallback scoring model: {active_model}")
                        break
            time.sleep(0.8 * attempt)

    # Fallback if LLM fails
    return {"score": 50, "justification": "Scoring failed due to API / parsing error"}


def run_ranker(limit: int = 150, platform: Optional[str] = None) -> Dict[str, int]:
    """
    Fetch unscored jobs from DB, evaluate them against resume.txt with Groq,
    and persist results. Supports platform filtering or balanced multi-platform ranking.
    """
    settings = load_settings()
    min_score = settings.get("filters", {}).get("min_relevance_score", 75)
    model = settings.get("llm", {}).get("model", "openai/gpt-oss-120b")

    try:
        resume_text = load_resume()
    except Exception as e:
        logger.error(f"Cannot run ranker: {e}")
        return {"processed": 0, "qualified": 0}

    client = get_groq_client()
    if not client:
        print("\n[ERROR] GROQ_API_KEY is not set. Please create a .env file with your key:")
        print("GROQ_API_KEY=gsk_...\n")
        return {"processed": 0, "qualified": 0}

    unscored = get_unscored_jobs(limit=limit, platform=platform)
    if not unscored:
        logger.info(f"No unscored jobs found in database{' for ' + platform if platform else ''}.")
        return {"processed": 0, "qualified": 0}

    target_desc = f" for platform '{platform}'" if platform else " across platforms"
    logger.info(f"Ranking {len(unscored)} unscored jobs{target_desc} using Groq ({model})...")
    
    stats = {"processed": 0, "qualified": 0, "skipped": 0}
    
    for job in unscored:
        p_name = str(job.get("platform") or "naukri").capitalize()
        logger.info(f"Scoring #{job['id']} [{p_name}]: '{job['title']}' at '{job['company']}'")

        # Strict domain pre-filter: ensure job strictly matches target domains
        strict_domain = settings.get("filters", {}).get("strict_domain_match", True)
        if strict_domain:
            from .filters import is_domain_matching
            cand_roles = settings.get("candidate", {}).get("target_roles") or settings.get("filters", {}).get("target_domains")
            matched, d_name = is_domain_matching(job.get("title", ""), job.get("skills", ""), job.get("description", ""), target_domains=cand_roles)
            if not matched:
                reason = f"Skipped: Title '{job.get('title')}' does not match candidate target domains ({', '.join(cand_roles) if cand_roles else 'Data Science, GenAI, ML, AI'})"
                logger.info(f"-> [SKIPPED - Domain Filter] #{job['id']}: {reason}")
                update_job_score(job["id"], 0, reason, "skipped")
                stats["processed"] += 1
                stats["skipped"] += 1
                continue

        # Experience pre-filter: only if strict_experience_match is True
        strict_exp = settings.get("filters", {}).get("strict_experience_match", False)
        if strict_exp:
            from .filters import is_experience_matching, extract_experience_from_text
            profile_exp = settings.get("candidate", {}).get("experience_years")
            target_exp = float(
                settings.get("search", {}).get("experience_years")
                if settings.get("search", {}).get("experience_years") is not None
                else (profile_exp if profile_exp is not None else 0)
            )
            min_exp = float(settings.get("filters", {}).get("experience_min", 0))
            max_exp_raw = settings.get("filters", {}).get("experience_max")
            max_exp = float(max_exp_raw if max_exp_raw is not None else (profile_exp if profile_exp is not None else 99))
            inc_0_2 = settings.get("filters", {}).get("include_entry_level_0_to_2", True)
            upper_stretch = float(settings.get("filters", {}).get("experience_upper_tolerance", 3.0))

            exp_str = job.get("experience", "")
            if not exp_str or not exp_str.strip():
                exp_str = extract_experience_from_text(f"{job.get('title', '')} {job.get('description', '')}") or ""

            if not is_experience_matching(
                exp_str, 
                target_exp_years=target_exp, 
                min_tolerance_years=min_exp, 
                max_tolerance_years=max_exp, 
                strict_match=True, 
                include_0_to_2=inc_0_2,
                upper_stretch_years=upper_stretch,
            ):
                reason = f"Skipped: Experience '{exp_str or 'Unspecified'}' outside eligible bounds ({min_exp}-{max_exp} Yrs, cap {max_exp + upper_stretch})"
                logger.info(f"-> [SKIPPED - Exp Filter] #{job['id']}: {reason}")
                update_job_score(job["id"], 0, reason, "skipped")
                stats["processed"] += 1
                stats["skipped"] += 1
                continue

        result = score_job_fit(client, resume_text, job, model=model, settings=settings)
        score = result["score"]
        justification = result["justification"]
        
        status = "scored" if score >= min_score else "skipped"
        update_job_score(job["id"], score, justification, status)
        
        stats["processed"] += 1
        if status == "scored":
            stats["qualified"] += 1
            logger.info(f"-> [QUALIFIED] Score: {score}/100 | {justification}")
        else:
            stats["skipped"] += 1
            logger.info(f"-> [SKIPPED] Score: {score}/100 | {justification}")

        # Minor pause between LLM calls to respect rate limits
        time.sleep(0.5)

    logger.info(
        f"Ranking Complete: {stats['processed']} scored, "
        f"{stats['qualified']} qualified (score >= {min_score}), {stats['skipped']} skipped."
    )
    return stats
