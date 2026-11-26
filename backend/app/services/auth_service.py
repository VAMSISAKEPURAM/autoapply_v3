"""
Backend Auth Service: User registration, password verification, and session lifecycle.
"""
import json
import time
from typing import Dict, Any, Tuple, Optional

from ..core.security import hash_password, verify_password, create_session_token, verify_session_token
from ..database.db import (
    register_user,
    authenticate_user,
    get_user_by_id,
    get_user_entitlement
)
from ..core.config import DATA_DIR
from ..core.logging import setup_logger

logger = setup_logger("auth_service")

ACTIVE_USER_FILE = DATA_DIR / "active_user.json"


def save_active_user_session(user: Dict[str, Any], token: str) -> None:
    """Save active signed-in user session to storage/data/active_user.json."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        entitlement = get_user_entitlement(user["id"])
        plan_name = entitlement.get("planId") or entitlement.get("plan") or "free"
        is_pro_val = entitlement.get("isPro") if "isPro" in entitlement else entitlement.get("is_pro", False)
        data = {
            "id": user["id"],
            "email": user["email"],
            "displayName": user.get("display_name") or user.get("name") or "User",
            "plan": plan_name,
            "is_pro": bool(is_pro_val),
            "token": token,
            "loggedInAt": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        with open(ACTIVE_USER_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        logger.info(f"Active user session saved for {user['email']}")
    except Exception as e:
        logger.warning(f"Failed to persist active user session: {e}")


def get_active_user_session() -> Optional[Dict[str, Any]]:
    """Retrieve currently active local user session if present."""
    if not ACTIVE_USER_FILE.exists():
        return None
    try:
        with open(ACTIVE_USER_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if data and "id" in data:
                return data
    except Exception:
        pass
    return None


def clear_active_user_session() -> None:
    """Clear active user session file."""
    if ACTIVE_USER_FILE.exists():
        try:
            ACTIVE_USER_FILE.unlink()
        except Exception:
            pass


def register_new_user(name: str, email: str, password: str, plan_id: str = "free") -> Tuple[bool, str, Optional[Dict[str, Any]], Optional[str]]:
    """Register a new user account with hashed password and return session token."""
    success, msg, user = register_user(name=name, email=email, password=password, plan_id=plan_id)
    if not success or not user:
        return False, msg, None, None

    token = create_session_token(user["id"], user["email"], user.get("role", "user"))
    return True, msg, user, token


def login_user(email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]], Optional[str]]:
    """Authenticate user credentials and issue cryptographic session token."""
    success, msg, user = authenticate_user(email, password)
    if not success or not user:
        return False, msg, None, None

    token = create_session_token(user["id"], user["email"], user.get("role", "user"))
    return True, msg, user, token


def get_current_user_profile(user_id: int) -> Optional[Dict[str, Any]]:
    """Get user profile and active entitlement tier."""
    user = get_user_by_id(user_id)
    if not user:
        return None
    entitlement = get_user_entitlement(user_id)
    return {
        "id": user["id"],
        "email": user["email"],
        "displayName": user["display_name"],
        "role": user.get("role", "user"),
        "signupPlan": user.get("signup_plan", "free"),
        "entitlement": entitlement
    }

