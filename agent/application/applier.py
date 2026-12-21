import os
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .utils import (
    load_settings, load_resume, random_delay, 
    setup_logger, SCREENSHOTS_DIR
)
from .db import (
    get_jobs_for_application, 
    update_job_apply_status
)
from .ranker import get_groq_client

logger = setup_logger("applier")
console = Console(legacy_windows=False)

CHATBOT_CONTAINER_SELECTOR = (
    "div._chatBotContainer, div.chatbot_Drawer, div[id*='chatbot'], "
    "div.bot-chat-container, div.chatbot_Overlay, div[class*='chatBot'], "
    "div[class*='chatbot'], div[class*='botDrawer'], div.chatbot_DrawerContentWrapper"
)
CHATBOT_GREETING_PHRASES = (
    "thank you for showing interest",
    "kindly answer all the recruiter",
    "please answer the following",
)
CHATBOT_COMPLETION_PHRASES = (
    "thank you for applying",
    "thank you for your response",
    "successfully applied",
    "applied successfully",
    "application has been submitted",
    "application submitted",
    "already applied",
)


def _find_visible_chatbot_container(page: Page, timeout_sec: float = 5.0):
    """Find the first actually visible Naukri chatbot drawer (skipping hidden placeholder divs)."""
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            for loc in page.locator(CHATBOT_CONTAINER_SELECTOR).all():
                try:
                    if loc.is_visible(timeout=200):
                        txt = (loc.inner_text() or "").strip()
                        if txt or loc.locator("input, textarea, div[contenteditable='true'], .chip, button").count() > 0:
                            return loc
                except Exception:
                    continue
        except Exception:
            pass
        # Fallback: Naukri sometimes uses a drawer with "Type message here..." without "chatbot" class
        try:
            msg_input = page.locator("input[placeholder*='Type message' i], div[contenteditable='true'][data-placeholder*='Type message' i], textarea[placeholder*='Type message' i]").first
            if msg_input.count() > 0 and msg_input.is_visible(timeout=200):
                drawer = msg_input.locator("xpath=ancestor::div[contains(@class,'Drawer') or contains(@class,'drawer') or contains(@class,'bot') or contains(@class,'Overlay') or contains(@class,'modal')][1]").first
                if drawer.count() > 0 and drawer.is_visible(timeout=200):
                    return drawer
                return page.locator("body")
        except Exception:
            pass
        time.sleep(0.4)
    return None


def _fast_answer_common_question(question_text: str, settings: Dict[str, Any], options: Optional[List[str]] = None) -> Optional[str]:
    """Deterministic fallback answers grounded in settings.yaml for frequent Naukri recruiter questions."""
    if not question_text:
        return None
    q = question_text.lower()
    cand = settings.get("candidate", {}) or {}
    exp_yrs = str(int(round(float(cand.get("experience_years", 3)))))
    notice_days = str(cand.get("notice_period_days", 0))
    cur_ctc = str(cand.get("current_salary_lpa", 6))
    exp_ctc = str(cand.get("preferred_salary_lpa", 9))

    desired = None
    if any(k in q for k in ("how many years", "years of experience", "total experience", "relevant experience", "exp in")):
        desired = exp_yrs
    elif "notice period" in q or "how soon can you join" in q or "days to join" in q:
        desired = "Immediate" if notice_days == "0" else f"{notice_days} days"
    elif "immediate join" in q or "join immediately" in q:
        desired = "Yes" if notice_days in ("0", "15") else "No"
    elif "current ctc" in q or "current salary" in q or "present ctc" in q:
        desired = f"{cur_ctc}"
    elif "expected ctc" in q or "expected salary" in q:
        desired = f"{exp_ctc}"
    elif any(k in q for k in ("comfortable", "willing to relocate", "relocate", "work from office", "hybrid", "onsite", "on-site")):
        desired = "Yes"
    elif "current location" in q or "which city" in q or "residing" in q:
        prefs = cand.get("preferred_locations") or []
        city = next((p for p in prefs if p.lower() != "remote"), "Bengaluru")
        desired = city
    elif "email" in q:
        desired = cand.get("email") or None
    elif "phone" in q or "mobile" in q or "contact number" in q:
        desired = cand.get("phone") or None

    if desired is None:
        return None
    if not options:
        return str(desired)
    # Map deterministic intent to closest chip/option label
    d_low = str(desired).lower()
    for opt in options:
        o_low = opt.lower()
        if d_low == o_low or d_low in o_low:
            return opt
    if "notice" in q and notice_days == "0":
        for opt in options:
            if any(t in opt.lower() for t in ("immediate", "15 days", "serving")):
                return opt
    if d_low == "yes":
        for opt in options:
            if opt.lower().startswith("yes"):
                return opt
    return None


def answer_screening_questions_with_llm(
    resume_text: str, 
    job_title: str, 
    question_text: str, 
    options: List[str] = None
) -> str:
    """Use Groq LLM to answer employer screening questions accurately using candidate profile and resume."""
    client = get_groq_client()
    if not client:
        return options[0] if options else "Yes"

    settings = load_settings()
    model = settings.get("llm", {}).get("model", "openai/gpt-oss-120b")
    cand = settings.get("candidate", {})

    profile_context = f"""
Candidate Full Name: {cand.get('name', 'N/A')}
Candidate Email: {cand.get('email', 'N/A')}
Candidate Phone: {cand.get('phone', 'N/A')}
Years of Experience: {cand.get('experience_years', 'N/A')}
Current Salary (LPA): {cand.get('current_salary_lpa', 'N/A')}
Expected Salary (LPA): {cand.get('preferred_salary_lpa', 'N/A')}
Notice Period (Days): {cand.get('notice_period_days', '15')}
Preferred Locations: {', '.join(cand.get('preferred_locations', []))}
Portfolio / Links: {cand.get('portfolio_url', '')} | {cand.get('linkedin_url', '')} | {cand.get('github_url', '')}
Skills: {', '.join(cand.get('skills', []))}
"""

    options_prompt = f"Available options (choose one verbatim if suitable): {options}" if options else "Provide a short, direct text answer."
    prompt = f"""
Candidate Profile:
{profile_context}

Candidate Resume Text:
{resume_text}

Job Applying For: {job_title}
Employer Screening Question: "{question_text}"
{options_prompt}

Rules:
1. Provide a direct, professional, truthful response based strictly on the candidate profile and resume.
2. DO NOT invent facts. If asked for notice period, salary, location, or contact info, use the profile context above.
3. If options are provided, select the single best matching option verbatim.
4. If a numeric value (e.g., years of experience or notice period) is asked, output only the number or concise phrase.
5. Output ONLY the answer with no greetings or pleasantries.
"""

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=60
        )
        ans = response.choices[0].message.content.strip()
        if options and ans not in options:
            # Pick best matching option if close
            for opt in options:
                if opt.lower() in ans.lower() or ans.lower() in opt.lower():
                    return opt
        return ans
    except Exception as e:
        logger.warning(f"Failed to generate LLM screening answer: {e}")
        return options[0] if options else "Yes"



def _extract_latest_bot_question(container) -> str:
    """Read the most recent recruiter bot question text inside the Naukri chatbot container."""
    bot_msg_selectors = [
        ".botMsg",
        ".botItem .botText",
        "div[class*='botMsg']",
        "div[class*='botText']",
        "li[class*='bot']",
        "div[class*='bot-msg']",
        "div[class*='msgTxt']",
        "div[class*='question']",
        "p",
        "span[class*='msg']",
    ]
    for sel in bot_msg_selectors:
        try:
            items = container.locator(sel).all()
            for item in reversed(items):
                if item.is_visible(timeout=250):
                    txt = item.inner_text().strip()
                    txt_low = txt.lower()
                    if not txt or len(txt) <= 2:
                        continue
                    # Skip greeting bubble and pure typing indicators
                    if any(g in txt_low for g in CHATBOT_GREETING_PHRASES):
                        continue
                    if txt.replace("•", "").replace(".", "").strip() == "":
                        continue
                    return txt
        except Exception:
            continue
    try:
        raw = container.inner_text().strip()
        lines = [
            ln.strip() for ln in raw.splitlines()
            if ln.strip()
            and ln.strip().lower() not in ("save", "send", "next", "submit", "skip", "close")
            and not any(g in ln.lower() for g in CHATBOT_GREETING_PHRASES)
            and ln.replace("•", "").replace(".", "").strip() != ""
        ]
        if lines:
            return lines[-1]
    except Exception:
        pass
    return ""


def _wait_for_bot_question_ready(container, timeout_sec: float = 6.0) -> str:
    """Wait until Naukri's typing indicator clears and a real question bubble appears."""
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        q = _extract_latest_bot_question(container)
        if q:
            return q
        # Check if completed already
        if _is_chatbot_completed(container):
            return ""
        time.sleep(0.5)
    return _extract_latest_bot_question(container)


def _is_chatbot_completed(container) -> bool:
    """Return True when the Naukri chatbot displays a final submission confirmation or closes."""
    try:
        if not container.is_visible(timeout=500):
            return True
        text = container.inner_text().lower()
        return any(phrase in text for phrase in CHATBOT_COMPLETION_PHRASES)
    except Exception:
        return True


def _click_chatbot_send(container, fallback_field=None) -> bool:
    """Click an enabled Save/Send/Next/Submit button inside the chatbot, or press Enter."""
    send_selectors = [
        "button:has-text('Save')",
        "div.sendMsg",
        ".sendMsg",
        "button[type='submit']",
        ".send-btn",
        ".sendBtn",
        "div[class*='sendMsg']",
        "button:has-text('Send')",
        "button:has-text('Next')",
        "button:has-text('Submit')",
    ]
    for sel in send_selectors:
        try:
            btn = container.locator(sel).first
            if btn.count() > 0 and btn.is_visible(timeout=400):
                try:
                    if not btn.is_enabled(timeout=300):
                        continue
                except Exception:
                    pass
                btn.click(force=True)
                return True
        except Exception:
            continue
    if fallback_field is not None:
        try:
            fallback_field.press("Enter")
            return True
        except Exception:
            pass
    return False


def _handle_chatbot_choices(container, question_text: str, job_title: str, resume_text: str, settings: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, str]]:
    """Detect visible chip/button/radio options inside the chatbot and select the best option."""
    choice_selectors = [
        (".chip", False),
        (".bot-option", False),
        (".quick-reply button", False),
        ("div[class*='chip']", False),
        ("button[class*='option']", False),
        (".ssrc__radio-btn-container label", True),
        ("label[for]", True),
    ]
    skip_words = {"skip", "close", "cancel", "send", "save", "submit", "next"}

    candidates = []
    seen_texts = set()
    for sel, needs_confirm in choice_selectors:
        try:
            for el in container.locator(sel).all():
                if not el.is_visible(timeout=300):
                    continue
                txt = el.inner_text().strip()
                if not txt or txt.lower() in skip_words or txt in seen_texts:
                    continue
                seen_texts.add(txt)
                candidates.append((txt, el, needs_confirm))
        except Exception:
            continue

    if not candidates:
        return None

    options = [txt for txt, _, _ in candidates]
    chosen_text = _fast_answer_common_question(question_text, settings or {}, options=options)
    if not chosen_text:
        chosen_text = answer_screening_questions_with_llm(
            resume_text, job_title, question_text or "Select the best matching option", options=options
        )

    target_el = candidates[0][1]
    final_answer = candidates[0][0]
    needs_confirm = candidates[0][2]
    for txt, el, confirm_flag in candidates:
        if txt.lower() == chosen_text.lower() or chosen_text.lower() in txt.lower() or txt.lower() in chosen_text.lower():
            target_el = el
            final_answer = txt
            needs_confirm = confirm_flag
            break

    logger.info(f"[Naukri Chatbot] Q: '{question_text[:80]}' -> Selecting option: '{final_answer}'")
    target_el.click(force=True)
    random_delay(0.8, 1.4)

    # Only radio/label selections require clicking Save/Next/Submit
    if needs_confirm:
        for next_sel in ("button:has-text('Save')", "button:has-text('Next')", "button:has-text('Submit')"):
            try:
                btn = container.locator(next_sel).first
                if btn.count() > 0 and btn.is_visible(timeout=400) and btn.is_enabled(timeout=300):
                    btn.click(force=True)
                    break
            except Exception:
                continue

    return {"question": question_text or "Chatbot option", "answer": final_answer}


def _handle_chatbot_text_input(container, question_text: str, job_title: str, resume_text: str, settings: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, str]]:
    """Detect visible text/number/contenteditable input inside the chatbot, type answer, and click Save/Send."""
    input_selectors = [
        "input[placeholder*='Type message' i]",
        "textarea[placeholder*='Type message' i]",
        "div[contenteditable='true']",
        "input[type='text']",
        "input[type='number']",
        "input[type='tel']",
        "input:not([type])",
        "textarea",
    ]
    for sel in input_selectors:
        try:
            for field in container.locator(sel).all():
                if not field.is_visible(timeout=300):
                    continue
                placeholder = field.get_attribute("placeholder") or field.get_attribute("aria-label") or ""
                effective_q = question_text or placeholder or "Screening Question"
                # Prefer deterministic profile-grounded answer for frequent numeric/CTC/notice questions
                answer = _fast_answer_common_question(effective_q, settings or {})
                if not answer:
                    answer = answer_screening_questions_with_llm(resume_text, job_title, effective_q)
                answer = str(answer).strip() or "Yes"
                logger.info(f"[Naukri Chatbot] Q: '{effective_q[:80]}' -> Answering: '{answer}'")

                is_contenteditable = (field.get_attribute("contenteditable") or "").lower() == "true"
                field.click(force=True)
                if is_contenteditable:
                    try:
                        field.press("Control+A")
                        field.press("Backspace")
                        field.press_sequentially(answer, delay=25)
                    except Exception:
                        field.fill(answer)
                else:
                    field.fill("")
                    try:
                        field.press_sequentially(answer, delay=20)
                    except Exception:
                        field.fill(answer)
                # Trigger input/change events so Naukri enables the Save button
                try:
                    field.dispatch_event("input")
                    field.dispatch_event("change")
                except Exception:
                    pass
                random_delay(0.5, 1.0)
                _click_chatbot_send(container, fallback_field=field)
                return {"question": effective_q, "answer": answer}
        except Exception:
            continue
    return None


def check_and_fill_screening_questions(page: Page, job: Dict[str, Any], resume_text: str) -> List[Dict[str, str]]:
    """Detect and fill screening questions in Naukri application modals/chatbots."""
    qa_list: List[Dict[str, str]] = []
    job_title = job.get("title", "")
    settings = load_settings()

    try:
        chatbot_container = _find_visible_chatbot_container(page, timeout_sec=5.5)
        if chatbot_container is not None:
            logger.info("Naukri chatbot / screening modal detected.")

            idle_turns = 0
            last_sig = None
            same_sig_count = 0
            for _ in range(15):  # Support multi-step recruiter chatbots (up to 15 prompts)
                if _is_chatbot_completed(chatbot_container):
                    logger.info("[Naukri Chatbot] Conversation completed.")
                    break

                # Wait for typing dots (...) to finish and the actual question bubble to render
                question_text = _wait_for_bot_question_ready(chatbot_container, timeout_sec=5.5)
                if _is_chatbot_completed(chatbot_container):
                    logger.info("[Naukri Chatbot] Conversation completed.")
                    break

                # 1. Try select dropdowns if present
                answered_turn = False
                turn_qa = None
                try:
                    selects = chatbot_container.locator("select").all()
                    for sel_el in selects:
                        if sel_el.is_visible(timeout=300):
                            opt_texts = [o.inner_text().strip() for o in sel_el.locator("option").all() if o.inner_text().strip()]
                            if opt_texts:
                                chosen = _fast_answer_common_question(question_text, settings, options=opt_texts) or answer_screening_questions_with_llm(resume_text, job_title, question_text, options=opt_texts)
                                sel_el.select_option(label=chosen)
                                turn_qa = {"question": question_text or "Dropdown", "answer": chosen}
                                _click_chatbot_send(chatbot_container)
                                answered_turn = True
                                break
                except Exception:
                    pass

                # 2. Try chip/button/radio options using LLM / profile selection
                if not answered_turn:
                    choice_qa = _handle_chatbot_choices(chatbot_container, question_text, job_title, resume_text, settings=settings)
                    if choice_qa:
                        turn_qa = choice_qa
                        answered_turn = True

                # 3. Try text / number / contenteditable input
                if not answered_turn:
                    text_qa = _handle_chatbot_text_input(chatbot_container, question_text, job_title, resume_text, settings=settings)
                    if text_qa:
                        turn_qa = text_qa
                        answered_turn = True

                if answered_turn and turn_qa:
                    sig = (turn_qa["question"].lower().strip(), turn_qa["answer"].lower().strip())
                    if sig == last_sig:
                        same_sig_count += 1
                        if same_sig_count >= 2:
                            logger.warning(f"[Naukri Chatbot] Same prompt repeated '{turn_qa['question'][:60]}'; exiting loop to avoid stall.")
                            break
                    else:
                        same_sig_count = 0
                        last_sig = sig
                        qa_list.append(turn_qa)
                    idle_turns = 0
                    random_delay(1.5, 2.5)
                else:
                    idle_turns += 1
                    if idle_turns >= 3:
                        break
                    random_delay(1.0, 1.5)

        # Check standard non-chatbot modal input fields
        text_inputs = page.locator(
            "div.drawer input[type='text']:visible, div.drawer textarea:visible, "
            "div[role='dialog'] input[type='text']:visible, div[role='dialog'] textarea:visible"
        ).all()
        for field in text_inputs:
            if field.input_value().strip():
                continue
            label = field.get_attribute("placeholder") or field.get_attribute("aria-label") or field.get_attribute("name") or "Screening Question"
            answer = answer_screening_questions_with_llm(resume_text, job_title, label)
            field.fill(answer)
            qa_list.append({"question": label, "answer": answer})
            random_delay(0.5, 1.0)

    except Exception as e:
        logger.warning(f"Notice while handling screening questions: {e}")

    return qa_list


def apply_to_single_job(
    page: Page, 
    job: Dict[str, Any], 
    settings: Dict[str, Any], 
    resume_text: str
) -> str:
    """
    Process application flow for a single job posting.
    Returns result status: 'applied', 'staged', 'manual_needed', 'skipped', or 'failed'.
    """
    url = job.get("url", "")
    job_id = job.get("id")
    platform = job.get("platform", "naukri")
    dry_run = settings.get("execution", {}).get("dry_run", True)
    interactive = settings.get("execution", {}).get("interactive_approval", True)

    logger.info(f"\n=======================================================")
    logger.info(f"Opening Job #{job_id}: {job.get('title')} at {job.get('company')} [{platform.capitalize()}]")
    logger.info(f"URL: {url}")
    logger.info(f"Fit Score: {job.get('relevance_score')}/100")
    logger.info(f"=======================================================")

    # Deduplication check: check if already applied in DB
    from .db import is_job_already_applied
    if is_job_already_applied(platform, url):
        logger.info(f"Job already marked as applied in database: {url}")
        return "already applied"

    # Strict Experience Enforcement: derive allowed range from user profile (candidate.experience_years)
    strict_exp = settings.get("filters", {}).get("strict_experience_match", True)
    if strict_exp:
        from .filters import is_experience_matching, extract_experience_from_text
        profile_exp = settings.get("candidate", {}).get("experience_years")
        target_exp = float(
            settings.get("search", {}).get("experience_years")
            if settings.get("search", {}).get("experience_years") is not None
            else (profile_exp if profile_exp is not None else 1)
        )
        min_exp = float(settings.get("filters", {}).get("experience_min", 0))
        max_exp = float(
            settings.get("filters", {}).get("experience_max")
            if settings.get("filters", {}).get("experience_max") is not None
            else (profile_exp if profile_exp is not None else target_exp)
        )
        inc_0_2 = settings.get("filters", {}).get("include_entry_level_0_to_2", True)
        upper_stretch = float(settings.get("filters", {}).get("experience_upper_tolerance", 3.0))
        
        job_exp = job.get("experience", "")
        if not job_exp or not job_exp.strip():
            job_exp = extract_experience_from_text(f"{job.get('title', '')} {job.get('description', '')}") or ""

        if not is_experience_matching(
            job_exp, 
            target_exp_years=target_exp, 
            min_tolerance_years=min_exp, 
            max_tolerance_years=max_exp, 
            strict_match=True, 
            include_0_to_2=inc_0_2,
            upper_stretch_years=upper_stretch,
        ):
            logger.warning(f"Apply REJECT [Strict Experience Rule]: Job #{job_id} experience '{job_exp}' outside eligible bounds ({min_exp}-{max_exp} Yrs, cap {max_exp + upper_stretch}).")
            update_job_apply_status(job_id, "skipped", error_message=f"Experience '{job_exp}' outside eligible bounds ({min_exp}-{max_exp} Yrs, cap {max_exp + upper_stretch})")
            return "skipped"

    try:
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        random_delay(2.5, 4.0)
    except Exception as e:
        logger.error(f"Failed to navigate to job page: {e}")
        update_job_apply_status(job_id, "failed", error_message=f"Navigation failed: {e}")
        return "failed"

    # Check if already applied on site (avoid broken comma-separated text= matching 'Applied AI')
    already_selectors = [
        "#already-applied",
        ".already-applied",
        "span.already-applied",
        "button:has-text('Already Applied')",
        "span:has-text('Already Applied')",
        "button:text-is('Applied')",
    ]
    for a_sel in already_selectors:
        try:
            a_loc = page.locator(a_sel).first
            if a_loc.count() > 0 and a_loc.is_visible(timeout=500):
                logger.info(f"Job shows as already applied on platform ({a_sel}).")
                update_job_apply_status(job_id, "already applied", error_message="Detected already applied tag on platform")
                return "already applied"
        except Exception:
            continue

    # Identify Apply button (wait for Naukri SPA hydration)
    apply_btn = None
    apply_selectors = [
        "#apply-button",
        "button.styles_apply-button__uJI3A",
        ".apply-button",
        "button[id*='apply']",
        "button:has-text('Apply on Naukri')",
        "button:has-text('Apply on company site')",
        "a:has-text('Apply on company site')",
        "button:has-text('Apply')",
        "a.apply-btn"
    ]

    for wait_attempt in range(2):
        for selector in apply_selectors:
            try:
                btn = page.locator(selector).first
                if btn.count() > 0 and btn.is_visible(timeout=1200):
                    apply_btn = btn
                    break
            except Exception:
                continue
        if apply_btn or wait_attempt == 1:
            break
        random_delay(1.5, 2.5)

    if not apply_btn:
        logger.warning("No visible Apply button found on page.")
        update_job_apply_status(job_id, "failed", error_message="Apply button not located")
        return "failed"

    btn_text = apply_btn.inner_text().strip()
    logger.info(f"Detected Apply Button: '{btn_text}'")

    # Check for external company site redirect
    if "company site" in btn_text.lower() or "external" in btn_text.lower():
        logger.info("Job requires external application on employer website. Marking as External Redirect.")
        update_job_apply_status(job_id, "external redirect", error_message="External employer website redirect")
        return "external redirect"


    # Click Apply to open native flow / questionnaire
    try:
        apply_btn.click()
        random_delay(2.0, 3.5)
    except Exception as e:
        logger.error(f"Failed to click Apply button: {e}")
        update_job_apply_status(job_id, "failed", error_message=f"Apply click failed: {e}")
        return "failed"

    # Handle questionnaire if present
    qa_list = check_and_fill_screening_questions(page, job, resume_text)
    
    # Capture staged screenshot
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    screenshot_name = f"staged_job_{job_id}_{timestamp}.png"
    screenshot_path = SCREENSHOTS_DIR / screenshot_name
    
    try:
        page.screenshot(path=str(screenshot_path), full_page=False)
        logger.info(f"Pre-submit screenshot captured at {screenshot_path}")
    except Exception as e:
        logger.debug(f"Screenshot capture notice: {e}")
        screenshot_path = None

    qa_str = "\n".join([f"Q: {item['question']} -> A: {item['answer']}" for item in qa_list]) if qa_list else "None"

    # Render Review Panel in terminal
    table = Table(title=f"Application Review: Job #{job_id}", show_header=False)
    table.add_column("Field", style="cyan bold", width=16)
    table.add_column("Value", style="white")

    table.add_row("Title", str(job.get("title")))
    table.add_row("Company", str(job.get("company")))
    table.add_row("Location", str(job.get("location")))
    table.add_row("Experience", str(job.get("experience")))
    table.add_row("Fit Score", f"{job.get('relevance_score')}/100")
    table.add_row("Justification", str(job.get("justification")))
    table.add_row("Screening Q&A", qa_str)
    table.add_row("Screenshot", str(screenshot_path) if screenshot_path else "N/A")
    table.add_row("Mode", "[yellow]DRY-RUN[/yellow]" if dry_run else "[green]LIVE[/green]")

    console.print(Panel(table, title="[bold green]Human Approval Checkpoint[/bold green]", expand=False))

    if dry_run:
        console.print("[yellow][DRY-RUN MODE][/yellow] Application staged and saved. Final submit button was NOT clicked.")
        update_job_apply_status(
            job_id, 
            status="staged", 
            screening_qa=qa_str, 
            screenshot_path=str(screenshot_path) if screenshot_path else None
        )
        return "staged"

    if interactive:
        choice = input("\nAction: [Y] Approve & Submit | [S] Skip | [M] Mark Manual | [Q] Quit: ").strip().lower()
        if choice in ["y", "yes"]:
            return execute_final_submit(page, job_id, qa_str, str(screenshot_path) if screenshot_path else None)
        elif choice in ["s", "skip"]:
            update_job_apply_status(job_id, "skipped")
            console.print("[yellow]Job skipped.[/yellow]")
            return "skipped"
        elif choice in ["m", "manual"]:
            update_job_apply_status(job_id, "manual_needed")
            console.print("[blue]Marked as manual application needed.[/blue]")
            return "manual_needed"
        elif choice in ["q", "quit"]:
            console.print("[red]Quitting apply sequence.[/red]")
            return "quit"
        else:
            console.print("[yellow]Unrecognized input. Marking as staged.[/yellow]")
            update_job_apply_status(job_id, "staged")
            return "staged"
    else:
        # Auto submit without prompt if interactive is disabled and dry_run is false
        return execute_final_submit(page, job_id, qa_str, str(screenshot_path) if screenshot_path else None)


def execute_final_submit(page: Page, job_id: int, qa_str: str, screenshot_path: Optional[str]) -> str:
    """Click the final submission button and verify success toast."""
    try:
        # Check if chatbot has already submitted or shows success
        success_indicators = [
            "text='Successfully Applied'",
            "text='Applied successfully'",
            "text='Application submitted'",
            "text='Thank you for applying'",
            "text='You have successfully applied'",
            ".apply-message",
            ".success-message",
            ".chatbot_applied",
            "div._chatBotContainer:has-text('Applied')",
            "div[class*='chatbot']:has-text('Thank you')",
            "div[class*='chatbot']:has-text('successfully applied')",
        ]
        for ind in success_indicators:
            if page.locator(ind).first.is_visible(timeout=1500):
                console.print("[bold green]Application successfully submitted via chatbot![/bold green]")
                update_job_apply_status(job_id, "applied", screening_qa=qa_str, screenshot_path=screenshot_path)
                return "applied"

        # Try clicking submit inside chatbot container first, then main page
        submit_selectors = [
            "div._chatBotContainer button:has-text('Apply')",
            "div._chatBotContainer button:has-text('Submit')",
            "div._chatBotContainer button:has-text('Save and Apply')",
            "button:has-text('Save and Apply')",
            "button:has-text('Submit')",
            "button.styles_apply-button__uJI3A"
        ]
        
        for sel in submit_selectors:
            btn = page.locator(sel).first
            if btn.is_visible(timeout=1000):
                logger.info(f"Clicking final submit button: '{sel}'")
                try:
                    btn.click(timeout=4000, force=True)
                except Exception:
                    page.evaluate("(el) => el.click()", btn.element_handle())
                
                random_delay(2.5, 4.0)
                break

        # Check success after click
        for ind in success_indicators:
            try:
                if page.locator(ind).first.is_visible(timeout=1500):
                    console.print("[bold green]Application successfully submitted![/bold green]")
                    update_job_apply_status(job_id, "applied", screening_qa=qa_str, screenshot_path=screenshot_path)
                    return "applied"
            except Exception:
                continue

        # Check if chatbot drawer is still open waiting on an unanswered required question
        open_bot = _find_visible_chatbot_container(page, timeout_sec=0.8)
        if open_bot is not None and not _is_chatbot_completed(open_bot):
            logger.warning(f"Job #{job_id}: Naukri chatbot drawer still open and incomplete after submit attempt.")
            update_job_apply_status(
                job_id,
                "manual_needed",
                screening_qa=qa_str,
                screenshot_path=screenshot_path,
                error_message="Chatbot remained open with unanswered screening question",
            )
            return "manual_needed"

        # Default to applied if drawer closed and no fatal error occurred
        console.print("[bold green]Application submitted successfully![/bold green]")
        update_job_apply_status(job_id, "applied", screening_qa=qa_str, screenshot_path=screenshot_path)
        return "applied"

    except Exception as e:
        logger.error(f"Error clicking final submit: {e}")
        update_job_apply_status(job_id, "failed", error_message=f"Submit error: {e}")
        return "failed"


def _resolve_active_user_id() -> int:
    """Resolve the active logged-in user ID from AGENT_SESSION_TOKEN or active_user.json."""
    import os
    token = os.getenv("AGENT_SESSION_TOKEN", "").strip()
    if token:
        try:
            from backend.app.core.security import verify_session_token
            payload = verify_session_token(token)
            if payload and payload.get("uid"):
                return int(payload["uid"])
        except Exception:
            pass
    try:
        from backend.app.services.auth_service import get_active_user_session
        session = get_active_user_session()
        if session and session.get("id"):
            return int(session["id"])
    except Exception:
        pass
    return 1


def _is_active_user_pro() -> bool:
    """Return True when the active user has an active Pro / Unlimited entitlement."""
    try:
        from backend.app.database.db import get_user_entitlement
        ent = get_user_entitlement(_resolve_active_user_id())
        return bool(ent.get("isPro") or ent.get("isUnlimited"))
    except Exception:
        return False


def _check_cloud_or_local_quota() -> bool:
    """Return True if user has remaining daily quota or is Pro; False if Free daily limit is reached."""
    import os
    cloud_url = os.getenv("CLOUD_API_URL", "").strip().rstrip("/")
    token = os.getenv("AGENT_SESSION_TOKEN", "").strip()
    if cloud_url and token:
        try:
            import httpx
            resp = httpx.post(
                f"{cloud_url}/api/quota/check",
                headers={"Authorization": f"Bearer {token}"},
                timeout=10.0,
            )
            if resp.status_code == 200:
                return bool(resp.json().get("allowed", True))
            if resp.status_code in (401, 429):
                return False
        except Exception as e:
            logger.warning(f"Cloud quota check failed: {e}")
            return True
    try:
        from backend.app.database.db import get_user_entitlement
        user_id = _resolve_active_user_id()
        ent = get_user_entitlement(user_id)
        if ent.get("isPro") or ent.get("isUnlimited"):
            return True
        return not ent.get("isQuotaExceeded", False)
    except Exception:
        return True


def _consume_cloud_or_local_quota(platform: str, job_id: int) -> None:
    """Record a submitted application against the active user's usage records."""
    import os
    cloud_url = os.getenv("CLOUD_API_URL", "").strip().rstrip("/")
    token = os.getenv("AGENT_SESSION_TOKEN", "").strip()
    if cloud_url and token:
        try:
            import httpx
            httpx.post(
                f"{cloud_url}/api/quota/consume",
                json={"platform": platform, "job_id": job_id, "status": "applied"},
                headers={"Authorization": f"Bearer {token}"},
                timeout=10.0,
            )
            return
        except Exception as e:
            logger.warning(f"Cloud quota consume failed: {e}")
    try:
        from backend.app.database.db import record_user_usage
        record_user_usage(_resolve_active_user_id(), job_id, platform, "applied")
    except Exception as e:
        logger.debug(f"Local/Neon usage record notice: {e}")


def run_applier(page: Page) -> Dict[str, int]:
    """Orchestrate apply process for top ranked jobs."""
    settings = load_settings()
    min_score = settings.get("filters", {}).get("min_relevance_score", 75)
    max_apps = settings.get("filters", {}).get("max_applications_per_run", 5)
    dry_run = settings.get("execution", {}).get("dry_run", False)

    try:
        resume_text = load_resume()
    except Exception as e:
        logger.error(f"Cannot run applier: {e}")
        return {"processed": 0}

    qualified_jobs = get_jobs_for_application(min_score=min_score, limit=max_apps)
    if not qualified_jobs:
        logger.info("No qualified scored jobs ready for application.")
        return {"processed": 0}

    logger.info(f"Starting application pipeline for {len(qualified_jobs)} qualified jobs (Score >= {min_score})...")
    
    stats = {"applied": 0, "staged": 0, "manual_needed": 0, "skipped": 0, "failed": 0}

    for job in qualified_jobs:
        if not dry_run and not _check_cloud_or_local_quota():
            logger.warning("Daily Free tier application quota reached. Stopping apply loop.")
            break
        result = apply_to_single_job(page, job, settings, resume_text)
        if result == "applied" and not dry_run:
            _consume_cloud_or_local_quota(job.get("platform", "naukri"), job.get("id"))
        if result == "quit":
            break
        stats[result] = stats.get(result, 0) + 1
        random_delay(4.0, 8.0) # Throttling between applications

    logger.info(f"\nApply Pipeline Finished: {stats}")
    return stats
