import re
import urllib.parse
from typing import Dict, Any, List, Optional, Tuple
from .utils import setup_logger

logger = setup_logger("filters")

# City alias dictionary mapping canonical cities to common spellings, tech hubs, and sub-regions
CITY_ALIASES: Dict[str, List[str]] = {
    "bengaluru": [
        "bengaluru", "bangalore", "blr", "electronic city", "whitefield", 
        "bellandur", "koramangala", "indiranagar", "marathahalli", "manyata", 
        "karnataka", "outer ring road"
    ],
    "hyderabad": [
        "hyderabad", "secunderabad", "hyd", "hitech city", "hitec city", 
        "gachibowli", "madhapur", "kondapur", "telangana", "cyberabad"
    ],
    "remote": [
        "remote", "work from home", "wfh", "virtual", "telecommute", 
        "work-from-home", "anywhere", "pan india", "any location"
    ],
    "pune": [
        "pune", "hinjewadi", "magarpatta", "kharadi", "baner", "maharashtra", "viman nagar"
    ],
    "mumbai": [
        "mumbai", "bombay", "navi mumbai", "thane", "andheri", "bkc", "bandra", "goregaon", "powai"
    ],
    "delhi": [
        "delhi", "new delhi", "ncr", "delhi ncr", "delhi/ncr"
    ],
    "noida": [
        "noida", "greater noida", "noida expressway", "uttar pradesh", "up"
    ],
    "gurgaon": [
        "gurgaon", "gurugram", "cyber city", "golf course road", "haryana", "sohna road", "manesar"
    ],
    "chennai": [
        "chennai", "madras", "omr", "t nagar", "velachery", "siruseri", "tamil nadu", "guindy"
    ],
    "kolkata": [
        "kolkata", "calcutta", "salt lake", "new town", "sector v", "west bengal"
    ],
    "ahmedabad": [
        "ahmedabad", "gandhinagar", "gift city", "gujarat"
    ]
}


def normalize_string(text: str) -> str:
    """Lowercase and strip punctuation."""
    if not text:
        return ""
    return re.sub(r"[^a-zA-Z0-9\s]", " ", text.lower()).strip()


def parse_experience_range(exp_str: str) -> Tuple[Optional[float], Optional[float]]:
    """
    Parse experience strings from job cards into (min_years, max_years).
    Examples:
    - '1-2 Yrs' -> (1.0, 2.0)
    - '0 - 2 years' -> (0.0, 2.0)
    - '3-5 Yrs' -> (3.0, 5.0)
    - '5+ Yrs' -> (5.0, 99.0)
    - '2 Yrs' -> (2.0, 2.0)
    - 'Fresher' -> (0.0, 0.5)
    - '1 to 2 years' -> (1.0, 2.0)
    """
    if not exp_str:
        return (None, None)

    exp_clean = exp_str.lower().strip()

    if "fresher" in exp_clean or "entry" in exp_clean:
        return (0.0, 1.0)

    # Match 'X - Y yrs' or 'X to Y yrs' or 'X-Y'
    range_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)", exp_clean)
    if range_match:
        return (float(range_match.group(1)), float(range_match.group(2)))

    # Match 'X+ yrs' or 'X + yrs'
    plus_match = re.search(r"(\d+(?:\.\d+)?)\s*\+", exp_clean)
    if plus_match:
        return (float(plus_match.group(1)), 99.0)

    # Match single number 'X yrs' or 'X year'
    single_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:yr|year)", exp_clean)
    if single_match:
        val = float(single_match.group(1))
        return (val, val)

    # Match just lone numbers if short
    lone_match = re.search(r"^(\d+(?:\.\d+)?)$", exp_clean)
    if lone_match:
        val = float(lone_match.group(1))
        return (val, val)

    return (None, None)


def extract_experience_from_text(text: str) -> Optional[str]:
    """
    Search text (such as job title or description) for explicit experience requirements.
    Examples: '1-2 years', '1 to 2 yrs', '2+ years', 'experience: 1-2'.
    """
    if not text:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)\s*(?:years?|yrs?|yr)\b", text, re.IGNORECASE)
    if m:
        return f"{m.group(1)}-{m.group(2)} Yrs"
    m = re.search(r"experience\s*[:\-]\s*(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if m:
        return f"{m.group(1)}-{m.group(2)} Yrs"
    m = re.search(r"(\d+(?:\.\d+)?)\s*\+\s*(?:years?|yrs?|yr)\b", text, re.IGNORECASE)
    if m:
        return f"{m.group(1)}+ Yrs"
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:years?|yrs?|yr)\s*(?:of\s*)?experience\b", text, re.IGNORECASE)
    if m:
        return f"{m.group(1)} Yrs"
    return None


def is_experience_matching(
    job_exp_str: str, 
    target_exp_years: float = 1.0,
    min_tolerance_years: Optional[float] = None,
    max_tolerance_years: Optional[float] = None,
    strict_match: bool = False,
    include_0_to_2: bool = True,
    upper_stretch_years: float = 3.0,
    allow_unspecified: bool = True,
) -> bool:
    """
    Verify if the job's stated experience range overlaps the candidate's eligibility.
    On Indian job portals (e.g. Naukri), roles accepting 3-year candidates are commonly
    listed as '1-4 Yrs', '2-5 Yrs', '3-5 Yrs', or '3-6 Yrs'. When strict_match is True:
    - Reject if job_min > allowed_max (candidate is underqualified)
    - Reject if job_max > allowed_max + upper_stretch_years (senior/lead-skewed role)
    - Allow unstated experience when allow_unspecified is True (many global portals omit Yrs on cards).
    """
    # If experience restrictions are lifted (non-strict mode with broad 0-90 bounds), allow all
    if not strict_match and (min_tolerance_years is None or min_tolerance_years <= 0) and (max_tolerance_years is None or max_tolerance_years >= 90):
        return True

    if not job_exp_str or not job_exp_str.strip():
        if strict_match and not allow_unspecified:
            logger.debug("Filter REJECT [Strict Experience]: No experience stated on job card")
            return False
        return True

    job_min, job_max = parse_experience_range(job_exp_str)
    if job_min is None and job_max is None:
        if strict_match and not allow_unspecified:
            logger.debug(f"Filter REJECT [Strict Experience]: Could not parse experience from '{job_exp_str}'")
            return False
        return True

    if min_tolerance_years is not None:
        allowed_min = min_tolerance_years
    elif strict_match:
        allowed_min = 0.0
    else:
        allowed_min = max(0.0, target_exp_years - 2.0)

    if max_tolerance_years is not None:
        allowed_max = max_tolerance_years
    elif strict_match:
        allowed_max = target_exp_years
    else:
        allowed_max = target_exp_years + 3.0

    # Allow ranges like '1-4', '2-5', '3-6' for a 3-year candidate while rejecting '4-9', '5-10', '3-8'
    effective_upper_cap = allowed_max + (max(0.0, float(upper_stretch_years)) if allowed_max < 90 else 0.0)

    # 1. Reject if job minimum exceeds candidate's experience (e.g. '4-9 Yrs' or '5-10 Yrs' for 3 Yrs)
    if job_min is not None and job_min > allowed_max:
        logger.debug(f"Filter REJECT [Experience too high]: Job requires '{job_exp_str}' (min {job_min}), allowed max is {allowed_max} Yrs")
        return False

    # 2. Reject if job maximum stretches far above candidate's level (e.g. '3-8 Yrs' or '2-10 Yrs')
    if job_max is not None and job_max > effective_upper_cap:
        logger.debug(f"Filter REJECT [Senior-skewed range]: Job requires '{job_exp_str}' (max {job_max}), upper cap is {effective_upper_cap} Yrs")
        return False

    # 3. Minimum experience check (if allowed_min > 0)
    if strict_match and allowed_min > 0:
        if include_0_to_2:
            if job_max is not None and job_max < allowed_min:
                logger.debug(f"Filter REJECT [Experience too low]: Job requires '{job_exp_str}' (max {job_max}), strictly requires >= {allowed_min} Yrs")
                return False
            return True
        else:
            if job_min is not None and job_min < allowed_min:
                logger.debug(f"Filter REJECT [Experience too low]: Job requires '{job_exp_str}' (min {job_min}), strictly requires >= {allowed_min} Yrs")
                return False
            return True

    return True


# Target domains & regex patterns
TARGET_DOMAINS: List[str] = [
    "Data Scientist",
    "GenAI Engineer",
    "Machine Learning Engineer",
    "AI Engineer"
]

DOMAIN_PATTERNS: Dict[str, List[str]] = {
    "data_scientist": [
        r"\bdata\s+scientist\b",
        r"\bdata\s+science\b",
        r"\bapplied\s+data\s+scientist\b",
        r"\bdata\s+science\s+engineer\b",
        r"\bprincipal\s+data\s+scientist\b",
        r"\blead\s+data\s+scientist\b",
        r"\bsenior\s+data\s+scientist\b",
        r"\bjr\.?\s+data\s+scientist\b",
        r"\bjunior\s+data\s+scientist\b",
        r"\bdata\s+scientist\s+intern\b",
    ],
    "genai_engineer": [
        r"\bgen\s*ai\b",
        r"\bgenai\b",
        r"\bgenerative\s+ai\b",
        r"\bllm\b",
        r"\blarge\s+language\s+model\b",
        r"\bprompt\s+engineer\b",
        r"\brag\b",
        r"\blangchain\b",
        r"\bllamaindex\b",
    ],
    "machine_learning_engineer": [
        r"\bmachine\s+learning\b",
        r"\bml\s+engineer\b",
        r"\bml\s+developer\b",
        r"\bmle\b",
        r"\bmlops\b",
        r"\bdeep\s+learning\b",
        r"\bnlp\b",
        r"\bnatural\s+language\s+processing\b",
        r"\bcomputer\s+vision\b",
    ],
    "ai_engineer": [
        r"\bai\s+engineer\b",
        r"\bartificial\s+intelligence\b",
        r"\bai\s+developer\b",
        r"\bai\s*[/&_-]\s*ml\b",
        r"\bml\s*[/&_-]\s*ai\b",
        r"\bai\s+ml\b",
        r"\bpython\s+ai\b",
        r"\bapplied\s+ai\b",
        r"\bai\s+specialist\b",
        r"\bai\s+researcher\b",
        r"\bai\s+solutions\b",
        r"\bai\s+consultant\b",
        r"\bai\s+software\b",
    ]
}


def is_domain_matching(
    title: str, 
    skills: str = "", 
    description: str = "",
    target_domains: Optional[List[str]] = None
) -> Tuple[bool, Optional[str]]:
    """
    Check if a job role strictly matches candidate's target domains:
    - Data Scientist
    - GenAI Engineer
    - Machine Learning Engineer
    - AI Engineer
    Returns (True, matched_domain) or (False, None).
    """
    if not title:
        return False, None

    title_lower = title.lower()

    # Prioritize user-configured candidate target domains / roles if specified
    if target_domains and isinstance(target_domains, list):
        for dom in target_domains:
            dom_cleaned = str(dom).strip().lower()
            if not dom_cleaned:
                continue
            if dom_cleaned in title_lower:
                return True, dom
            if skills and dom_cleaned in skills.lower():
                return True, dom

    # 1. Primary check: Job Title match
    for domain_key, patterns in DOMAIN_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, title_lower):
                return True, domain_key

    # 2. Standalone "AI" in title (e.g. "AI Lead", "AI Architect", "Lead AI")
    if re.search(r"\bai\b", title_lower):
        return True, "ai_engineer"

    # 3. Contextual check: Generic developer/engineer roles with explicit AI/ML focus in skills or title
    generic_tech_roles = [
        "python", "software engineer", "developer", "research engineer", 
        "research scientist", "algorithm engineer", "consultant"
    ]
    is_generic = any(role in title_lower for role in generic_tech_roles)
    if is_generic:
        combined_text = f"{title_lower} {skills.lower()} {description[:300].lower()}"
        for domain_key, patterns in DOMAIN_PATTERNS.items():
            for pat in patterns:
                if re.search(pat, combined_text):
                    return True, domain_key

    return False, None


def is_location_matching(
    job_location_str: str, 
    preferred_locations: List[str],
    strict_match: bool = True
) -> bool:
    """
    Verify if the job's location matches any of the candidate's preferred locations.
    Uses canonical city aliases and handles remote/hybrid work designations.
    """
    if not preferred_locations:
        return True

    if not job_location_str or not job_location_str.strip():
        return not strict_match

    job_loc_norm = normalize_string(job_location_str)

    # Check if job is Remote / WFH (almost universally matches any preferred location)
    for alias in CITY_ALIASES["remote"]:
        if alias in job_loc_norm:
            return True

    # Check against each preferred location and its aliases
    for pref in preferred_locations:
        pref_norm = pref.strip().lower()
        if pref_norm in job_loc_norm:
            return True

        aliases = CITY_ALIASES.get(pref_norm, [pref_norm])
        for alias in aliases:
            if alias in job_loc_norm:
                return True

    if strict_match:
        logger.debug(f"Filter REJECT [Location mismatch]: Job location '{job_location_str}' does not match preferred {preferred_locations}")
        return False

    return True


def filter_job_card(
    job_card_data: Dict[str, Any],
    settings: Dict[str, Any]
) -> Tuple[bool, str]:
    """
    Apply comprehensive pre-filters (Experience, City, Domain Relevance) on a scraped job card.
    Returns (True, 'passed') if the job satisfies all criteria, or (False, reason) if rejected.
    """
    cand_cfg = settings.get("candidate", {})
    search_cfg = settings.get("search", {})
    filters_cfg = settings.get("filters", {})

    profile_exp = cand_cfg.get("experience_years")
    target_exp = float(search_cfg.get("experience_years") if search_cfg.get("experience_years") is not None else (profile_exp if profile_exp is not None else 0))
    min_exp_tol = filters_cfg.get("experience_min")
    max_exp_tol = filters_cfg.get("experience_max")
    if min_exp_tol is not None:
        min_exp_tol = float(min_exp_tol)
    elif profile_exp is not None:
        min_exp_tol = 0.0
    if max_exp_tol is not None:
        max_exp_tol = float(max_exp_tol)
    elif profile_exp is not None:
        max_exp_tol = float(profile_exp)

    preferred_locations = search_cfg.get("locations", ["Remote", "Bengaluru"])
    strict_loc = filters_cfg.get("strict_location_match", False)

    # 1. Experience Check (fresher to experienced supported)
    job_exp = job_card_data.get("experience", "")
    if not job_exp or not job_exp.strip():
        inferred = extract_experience_from_text(f"{job_card_data.get('title', '')} {job_card_data.get('description', '')}")
        if inferred:
            job_exp = inferred
            job_card_data["experience"] = inferred

    strict_exp = filters_cfg.get("strict_experience_match", False)
    include_0_to_2 = filters_cfg.get("include_entry_level_0_to_2", True)
    upper_stretch = float(filters_cfg.get("experience_upper_tolerance", 3.0))
    allow_unspec = bool(filters_cfg.get("allow_unspecified_experience", True))

    if not is_experience_matching(
        job_exp, 
        target_exp_years=target_exp, 
        min_tolerance_years=min_exp_tol, 
        max_tolerance_years=max_exp_tol,
        strict_match=strict_exp,
        include_0_to_2=include_0_to_2,
        upper_stretch_years=upper_stretch,
        allow_unspecified=allow_unspec,
    ):
        return False, f"Experience mismatch: job requires '{job_exp}', outside eligible range for {min_exp_tol}-{max_exp_tol} Yrs profile (upper cap {float(max_exp_tol) + upper_stretch if max_exp_tol is not None else 'any'} Yrs)"

    # 2. Location Check (Focus on Remote)
    job_loc = job_card_data.get("location", "")
    if not is_location_matching(job_loc, preferred_locations, strict_match=strict_loc):
        return False, f"Location mismatch: job location '{job_loc}' not in preferred {preferred_locations}"

    # 3. Domain Check (Must strictly belong to Data Scientist, GenAI Engineer, Machine Learning Engineer, or AI Engineer)
    strict_domain = filters_cfg.get("strict_domain_match", True)
    if strict_domain:
        title_raw = job_card_data.get("title", "")
        skills_raw = job_card_data.get("skills", "")
        desc_raw = job_card_data.get("description", "")
        matched_domain, domain_name = is_domain_matching(title_raw, skills=skills_raw, description=desc_raw)
        if not matched_domain:
            return False, f"Domain mismatch: '{title_raw}' does not match required domains (Data Scientist, GenAI Engineer, Machine Learning Engineer, AI Engineer)"

    # 4. Title Check (Filter out completely irrelevant roles)
    title = job_card_data.get("title", "").lower()
    negative_title_keywords = [
        "telecaller", "bpo", "customer care", "sales executive", "accountant", 
        "data entry", "receptionist", "driver", "graphic designer intern", "medical representative"
    ]
    for neg in negative_title_keywords:
        if neg in title:
            return False, f"Irrelevant job title role: contains '{neg}'"

    return True, "passed"


# Platform-specific Search URL Builders with Experience & City Filters

def build_naukri_search_url(keyword: str, location: str = "", experience_years: Optional[int] = None, job_age_days: int = 30) -> str:
    """
    Construct Naukri search URL with full query and path filters:
    - keyword (k)
    - location (l)
    - experience (experience)
    - freshness (jobAge)
    - work from home / remote (wfhType)
    """
    kw_slug = re.sub(r"[^a-zA-Z0-9]+", "-", keyword.strip().lower()).strip("-")
    loc_slug = re.sub(r"[^a-zA-Z0-9]+", "-", location.strip().lower()).strip("-") if location else ""

    is_remote = location.strip().lower() in ["remote", "work from home", "wfh"]

    if kw_slug and loc_slug and not is_remote:
        path = f"{kw_slug}-jobs-in-{loc_slug}"
    elif kw_slug:
        path = f"{kw_slug}-jobs"
    else:
        path = "jobs"

    params: Dict[str, Any] = {
        "k": keyword.strip()
    }
    
    if location and not is_remote:
        params["l"] = location.strip()

    if experience_years is not None and experience_years > 0:
        params["experience"] = str(int(experience_years))

    if job_age_days:
        params["jobAge"] = str(int(job_age_days))

    if is_remote:
        params["wfhType"] = "2"  # Naukri Remote WFH filter

    query_str = urllib.parse.urlencode(params)
    return f"https://www.naukri.com/{path}?{query_str}"


def build_linkedin_search_url(
    keyword: str, 
    location: str = "", 
    experience_years: Optional[int] = None, 
    job_age_days: int = 30, 
    easy_apply_only: bool = True
) -> str:
    """
    Construct LinkedIn search URL with:
    - keywords
    - location
    - Easy Apply (f_AL=true)
    - Experience level (f_E)
    - Time posted (f_TPR)
    - Remote / On-site (f_WT)
    """
    params: Dict[str, Any] = {
        "keywords": keyword.strip(),
        "sortBy": "R"
    }

    if easy_apply_only:
        params["f_AL"] = "true"

    is_remote = location.strip().lower() in ["remote", "work from home", "wfh"]
    if is_remote:
        params["f_WT"] = "2"  # Remote filter (omit location='Remote' so LinkedIn doesn't narrow geo)
    elif location:
        params["location"] = location.strip()

    # LinkedIn Experience Level Filter (f_E)
    if experience_years is not None and experience_years > 0:
        if experience_years <= 3:
            params["f_E"] = "2,3"      # Entry level, Associate (0-3 Yrs)
        elif experience_years <= 6:
            params["f_E"] = "3,4"      # Associate, Mid-Senior
        else:
            params["f_E"] = "4,5"      # Mid-Senior, Director

    # LinkedIn Date Posted Filter (f_TPR)
    if job_age_days:
        if job_age_days <= 1:
            params["f_TPR"] = "r86400"    # 24 hours
        elif job_age_days <= 7:
            params["f_TPR"] = "r604800"   # Past week
        else:
            params["f_TPR"] = "r2592000"  # Past month

    query_str = urllib.parse.urlencode(params)
    return f"https://www.linkedin.com/jobs/search/?{query_str}"


def build_indeed_search_url(keyword: str, location: str = "", experience_years: Optional[int] = None, job_age_days: int = 30) -> str:
    """Construct Indeed India search URL with experience, freshness, and location filters."""
    params: Dict[str, Any] = {
        "q": keyword.strip(),
        "fromage": str(min(job_age_days, 30))
    }
    if location:
        params["l"] = location.strip()

    # Experience level tag on Indeed
    if experience_years is not None and experience_years > 0:
        if experience_years <= 2:
            params["explvl"] = "ENTRY_LEVEL"
        elif experience_years <= 6:
            params["explvl"] = "MID_LEVEL"
        else:
            params["explvl"] = "SENIOR_LEVEL"

    query_str = urllib.parse.urlencode(params)
    return f"https://in.indeed.com/jobs?{query_str}"


def build_foundit_search_url(
    keyword: str, 
    location: str = "", 
    experience_years: Optional[int] = None, 
    min_exp: Optional[int] = None, 
    max_exp: Optional[int] = None
) -> str:
    """Construct Foundit (Monster India) search URL with experience range and location filters."""
    params: Dict[str, Any] = {
        "query": keyword.strip()
    }
    if experience_years is not None and experience_years > 0:
        params["experience"] = str(experience_years)
    if min_exp is not None and max_exp is not None and max_exp < 90:
        params["experienceRanges"] = f"{min_exp}~{max_exp}"
    if location:
        params["locations"] = location.strip()

    query_str = urllib.parse.urlencode(params)
    return f"https://www.foundit.in/srp/results?{query_str}"


def build_shine_search_url(keyword: str, location: str = "", experience_years: Optional[int] = None) -> str:
    """Construct Shine.com search URL with experience and city filters."""
    kw_slug = re.sub(r"[^a-zA-Z0-9]+", "-", keyword.strip().lower()).strip("-")
    loc_slug = re.sub(r"[^a-zA-Z0-9]+", "-", location.strip().lower()).strip("-") if location else ""

    if kw_slug and loc_slug:
        path = f"{kw_slug}-jobs-in-{loc_slug}"
    elif kw_slug:
        path = f"{kw_slug}-jobs"
    else:
        path = "job-search"

    params: Dict[str, Any] = {
        "q": keyword.strip()
    }
    if experience_years is not None and experience_years > 0:
        params["exp"] = str(experience_years)
    if location:
        params["loc"] = location.strip()

    query_str = urllib.parse.urlencode(params)
    return f"https://www.shine.com/job-search/{path}?{query_str}"


def build_instahyre_search_url(keyword: str, location: str = "", experience_years: Optional[int] = None) -> str:
    """Construct Instahyre search URL with experience and location parameters."""
    params: Dict[str, Any] = {
        "search": "true",
        "job_functions": keyword.strip()
    }
    if experience_years is not None and experience_years > 0:
        params["years_of_experience"] = str(experience_years)
    if location:
        params["location"] = location.strip()

    query_str = urllib.parse.urlencode(params)
    return f"https://www.instahyre.com/candidate/opportunities/?{query_str}"


# Semantic wrapper
def filter_job(job: Dict[str, Any], settings: Optional[Dict[str, Any]] = None) -> Tuple[bool, str]:
    """Filter job card using active search & eligibility criteria."""
    if settings is None:
        try:
            from agent.utils.utils import load_settings
            settings = load_settings()
        except Exception:
            settings = {"filters": {"locations": ["Bengaluru", "Remote"], "target_domains": ["ai", "genai", "data"]}}
    return filter_job_card(job, settings)


