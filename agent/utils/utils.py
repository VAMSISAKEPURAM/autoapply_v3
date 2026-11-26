import os
import sys
import random
import time
import logging
from logging.handlers import RotatingFileHandler
from urllib.parse import urlparse, urlunparse
from pathlib import Path
import yaml
from dotenv import load_dotenv

# Base paths (supports standard Python, monorepo layout, and PyInstaller frozen executable)
CURRENT_FILE = Path(__file__).resolve()
AGENT_DIR = CURRENT_FILE.parent.parent
REPO_ROOT = AGENT_DIR.parent

if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = AGENT_DIR

STORAGE_DIR = REPO_ROOT / "storage" if (REPO_ROOT / "storage").exists() else PROJECT_ROOT

CONFIG_DIR = AGENT_DIR / "config"
DATA_DIR = STORAGE_DIR / "data" if (STORAGE_DIR / "data").exists() else PROJECT_ROOT / "data"
LOGS_DIR = STORAGE_DIR / "logs" if (STORAGE_DIR / "logs").exists() else PROJECT_ROOT / "logs"
SCREENSHOTS_DIR = STORAGE_DIR / "screenshots" if (STORAGE_DIR / "screenshots").exists() else PROJECT_ROOT / "screenshots"
PROFILES_DIR = STORAGE_DIR / "profiles" if (STORAGE_DIR / "profiles").exists() else PROJECT_ROOT / "profiles"
SESSIONS_DIR = DATA_DIR / "sessions"
REPORTS_DIR = STORAGE_DIR / "reports" if (STORAGE_DIR / "reports").exists() else PROJECT_ROOT / "reports"
RESUMES_DIR = STORAGE_DIR / "resumes" if (STORAGE_DIR / "resumes").exists() else CONFIG_DIR

# Ensure runtime directories exist
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
PROFILES_DIR.mkdir(parents=True, exist_ok=True)
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Support bundled portable Playwright browsers if present
for browser_candidate in [REPO_ROOT / "browsers", AGENT_DIR / "browsers"]:
    if browser_candidate.exists():
        os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(browser_candidate))
        break

# Load environment variables
for env_candidate in [REPO_ROOT / ".env", AGENT_DIR / ".env", PROJECT_ROOT / ".env"]:
    if env_candidate.exists():
        load_dotenv(env_candidate)
        break


def load_settings():
    """Load settings from config/settings.yaml with safe defaults."""
    candidates = [
        CONFIG_DIR / "settings.yaml",
        REPO_ROOT / "config" / "settings.yaml"
    ]
    settings_path = None
    for c in candidates:
        if c.exists():
            settings_path = c
            break

    if not settings_path:
        raise FileNotFoundError(f"Configuration file not found in: {candidates}")
    
    with open(settings_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}
    
    return config


def load_resume():
    """Load plain-text resume content."""
    candidates = [
        RESUMES_DIR / "resume.txt",
        CONFIG_DIR / "resume.txt",
        REPO_ROOT / "config" / "resume.txt"
    ]
    for p in candidates:
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                return f.read().strip()
    raise FileNotFoundError(f"Resume file not found in: {candidates}")
    
    with open(resume_path, "r", encoding="utf-8") as f:
        return f.read().strip()


def normalize_job_url(raw_url: str) -> str:
    """
    Normalize Naukri job URLs by stripping tracking and query params.
    Example:
    'https://www.naukri.com/job-listings-python-dev-12345?src=search&sid=abc'
    -> 'https://www.naukri.com/job-listings-python-dev-12345'
    """
    if not raw_url:
        return ""
    parsed = urlparse(raw_url)
    # Reconstruct without query parameters or fragment
    clean_url = urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", "", ""))
    return clean_url.rstrip("/")


def random_delay(min_sec: float = 3.0, max_sec: float = 7.0):
    """Introduce human-like jitter delay."""
    delay = random.uniform(min_sec, max_sec)
    time.sleep(delay)


def setup_logger(name: str = "naukri_agent") -> logging.Logger:
    """Setup multi-output logger with rotating file and console handlers."""
    logger = logging.getLogger(name)
    if logger.hasHandlers():
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console Handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Date-based rotating log file handler
    log_file = LOGS_DIR / "agent.log"
    file_handler = RotatingFileHandler(
        log_file, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


def get_browser_context_args():
    """Returns realistic browser context arguments to avoid bot detection."""
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ]
    return {
        "user_agent": random.choice(user_agents),
        "viewport": {"width": 1366, "height": 768},
        "locale": "en-US",
        "timezone_id": "Asia/Kolkata",
        "permissions": ["geolocation"],
        "geolocation": {"latitude": 12.9716, "longitude": 77.5946}, # Bengaluru approx
    }
