"""
Shared Platform & Model Constants for AutoApply AI.
"""

AVAILABLE_PLATFORMS = [
    "naukri",
    "linkedin",
    "indeed",
    "foundit",
    "cutshort",
    "instahyre",
]

REMOTE_PLATFORMS = [
    "wellfound",
    "himalayas",
    "turing",
    "uplers",
]

SUPPORTED_PLATFORMS = AVAILABLE_PLATFORMS + REMOTE_PLATFORMS

PLATFORM_DISPLAY_NAMES = {
    "naukri": "Naukri.com",
    "linkedin": "LinkedIn",
    "indeed": "Indeed",
    "foundit": "Foundit (Monster)",
    "cutshort": "Cutshort",
    "instahyre": "Instahyre",
    "wellfound": "Wellfound",
    "himalayas": "Himalayas",
    "turing": "Turing",
    "uplers": "Uplers",
}

JOB_STATUS_SCRAPED = "scraped"
JOB_STATUS_SCORED = "scored"
JOB_STATUS_READY = "qualified"
JOB_STATUS_APPLIED = "applied"
JOB_STATUS_FAILED = "failed"
JOB_STATUS_SKIPPED = "skipped"

JOB_STATUS_LIFECYCLE = [
    JOB_STATUS_SCRAPED,
    JOB_STATUS_SCORED,
    JOB_STATUS_READY,
    JOB_STATUS_APPLIED,
    JOB_STATUS_FAILED,
    JOB_STATUS_SKIPPED,
]

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
FALLBACK_GROQ_MODELS = [
    "llama-3.1-8b-instant",
    "mixtral-8x7b-32768",
    "gemma2-9b-it",
]
