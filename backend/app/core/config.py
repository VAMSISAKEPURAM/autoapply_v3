"""
Backend Core Configuration and Path Management.
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

CURRENT_FILE = Path(__file__).resolve()
BACKEND_DIR = CURRENT_FILE.parent.parent.parent
REPO_ROOT = BACKEND_DIR.parent

# Centralized Storage Paths
STORAGE_DIR = REPO_ROOT / "storage"
DATA_DIR = STORAGE_DIR / "data"
LOGS_DIR = STORAGE_DIR / "logs"
REPORTS_DIR = STORAGE_DIR / "reports"
RESUMES_DIR = STORAGE_DIR / "resumes"
SCREENSHOTS_DIR = STORAGE_DIR / "screenshots"
PROFILES_DIR = STORAGE_DIR / "profiles"
SESSIONS_DIR = DATA_DIR / "sessions"
DB_PATH = DATA_DIR / "agent.db"

# Ensure directories exist
for d in [STORAGE_DIR, DATA_DIR, LOGS_DIR, REPORTS_DIR, RESUMES_DIR, SCREENSHOTS_DIR, PROFILES_DIR, SESSIONS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Load environment
for env_candidate in [REPO_ROOT / ".env", BACKEND_DIR / ".env"]:
    if env_candidate.exists():
        load_dotenv(env_candidate)
        break

# API & Server Configuration
ENV = os.getenv("ENV", "development").strip().lower()
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
ALLOWED_ORIGINS = [
    o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000").split(",") if o.strip()
]
CLOUD_API_URL = os.getenv("CLOUD_API_URL", "").strip().rstrip("/")
DATABASE_URL = os.getenv("DATABASE_URL", "")
DATABASE_URL_UNPOOLED = os.getenv("DATABASE_URL_UNPOOLED", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")
SECRET_KEY = os.getenv("SAAS_SECRET_KEY") or os.getenv("SECRET_KEY", "")

