"""
Shared Constants: Platform definitions, status lifecycles, and configuration defaults.
"""

SUPPORTED_PLATFORMS = [
    "naukri",
    "linkedin",
    "indeed",
    "shine",
    "foundit",
    "instahyre"
]

PLATFORM_DISPLAY_NAMES = {
    "naukri": "Naukri.com",
    "linkedin": "LinkedIn",
    "indeed": "Indeed",
    "shine": "Shine.com",
    "foundit": "Foundit (Monster)",
    "instahyre": "Instahyre"
}

JOB_STATUS_SCRAPED = "scraped"
JOB_STATUS_SCORED = "scored"
JOB_STATUS_READY = "ready_to_apply"
JOB_STATUS_APPLIED = "applied"
JOB_STATUS_FAILED = "failed"
JOB_STATUS_SKIPPED = "skipped"

JOB_STATUS_LIFECYCLE = [
    JOB_STATUS_SCRAPED,
    JOB_STATUS_SCORED,
    JOB_STATUS_READY,
    JOB_STATUS_APPLIED,
    JOB_STATUS_FAILED,
    JOB_STATUS_SKIPPED
]

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
FALLBACK_GROQ_MODELS = [
    "llama-3.1-8b-instant",
    "mixtral-8x7b-32768",
    "gemma2-9b-it"
]

