"""
Backend Security: Password hashing, verification, HMAC session tokens.
"""
import os
import time
import json
import hmac
import hashlib
import base64
import secrets
from pathlib import Path
from typing import Optional, Dict, Any, Tuple

from .config import DATA_DIR, REPO_ROOT
from .logging import setup_logger

logger = setup_logger("security")


_PLACEHOLDER_SECRETS = {
    "your_random_64_char_hex_secret_key",
    "autoapply_default_secret_key_2026",
    "changeme",
    "secret",
}


def get_secret_key() -> str:
    key = (os.getenv("SAAS_SECRET_KEY") or os.getenv("SECRET_KEY") or "").strip()
    if key in _PLACEHOLDER_SECRETS:
        key = ""
    if not key:
        key_file = DATA_DIR / ".secret_key"
        if key_file.exists():
            try:
                key = key_file.read_text(encoding="utf-8").strip()
            except Exception:
                pass
        if not key or key in _PLACEHOLDER_SECRETS:
            key = secrets.token_hex(32)
            try:
                key_file.write_text(key, encoding="utf-8")
            except Exception as e:
                logger.warning(f"Failed to persist generated secret key: {e}")
    return key


SECRET_KEY = get_secret_key()


def hash_password(password: str) -> str:
    """Hash password using Argon2id (with PBKDF2-HMAC-SHA256 fallback)."""
    try:
        from argon2 import PasswordHasher
        return PasswordHasher().hash(password)
    except ImportError:
        salt = secrets.token_hex(16)
        key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
        return f"pbkdf2:sha256:100000${salt}${key.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    """Verify plain password against stored Argon2id or PBKDF2-HMAC-SHA256 hash."""
    if not password_hash or not password:
        return False
    if password_hash.startswith("$argon2"):
        try:
            from argon2 import PasswordHasher
            return PasswordHasher().verify(password_hash, password)
        except Exception:
            return False
    try:
        parts = password_hash.split("$")
        if len(parts) != 3:
            return False
        algo_iter, salt, key_hex = parts
        iterations = int(algo_iter.split(":")[2])
        key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
        return hmac.compare_digest(key.hex(), key_hex)
    except Exception:
        return False


def create_session_token(user_id: int, email: str, role: str = "user", expires_in_days: int = 14) -> str:
    """Generate tamper-proof HMAC-SHA256 signed bearer token."""
    expires_at = int(time.time()) + (expires_in_days * 86400)
    payload = {
        "uid": user_id,
        "email": email,
        "role": role,
        "exp": expires_at,
        "iat": int(time.time())
    }
    raw_json = json.dumps(payload, separators=(',', ':'))
    b64_payload = base64.urlsafe_b64encode(raw_json.encode("utf-8")).decode("utf-8").rstrip("=")
    sig = hmac.new(SECRET_KEY.encode("utf-8"), b64_payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{b64_payload}.{sig}"


def verify_session_token(token: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """Verify cryptographic signature and expiry of session token."""
    if not token or "." not in token:
        return False, None
    try:
        b64_payload, signature = token.split(".", 1)
        expected_sig = hmac.new(SECRET_KEY.encode("utf-8"), b64_payload.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected_sig):
            logger.warning("Session token signature verification failed.")
            return False, None

        padded = b64_payload + "=" * ((4 - len(b64_payload) % 4) % 4)
        raw_json = base64.urlsafe_b64decode(padded.encode("utf-8")).decode("utf-8")
        data = json.loads(raw_json)

        if time.time() > data.get("exp", 0):
            logger.info("Session token has expired.")
            return False, None

        return True, data
    except Exception as e:
        logger.warning(f"Error parsing session token: {e}")
        return False, None

