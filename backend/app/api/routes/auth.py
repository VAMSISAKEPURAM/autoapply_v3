"""
Backend Auth Routes: Account registration, email/password login, profile retrieval, logout.
"""
import time
from collections import defaultdict
from fastapi import APIRouter, Request, HTTPException, Response, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any

from backend.app.services.auth_service import (
    register_new_user, 
    login_user, 
    get_current_user_profile,
    save_active_user_session,
    clear_active_user_session
)
from backend.app.services.platform_service import (
    reset_platform_session_state,
    restore_user_platform_sessions_from_db,
)
from backend.app.api.dependencies.auth_dep import get_current_user_optional, require_authenticated_user
from backend.app.database.db import get_user_entitlement, clear_dashboard_jobs, delete_user
from backend.app.core.config import LOGS_DIR, ENV

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# Simple in-memory per-IP rate limiter for auth endpoints (20 attempts / 60s)
_AUTH_RATE_BUCKETS: Dict[str, list] = defaultdict(list)
_AUTH_RATE_LIMIT = 20
_AUTH_RATE_WINDOW = 60.0


def _check_auth_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    bucket = [t for t in _AUTH_RATE_BUCKETS[client_ip] if now - t < _AUTH_RATE_WINDOW]
    if len(bucket) >= _AUTH_RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Too many authentication attempts. Please wait a minute and try again.")
    bucket.append(now)
    _AUTH_RATE_BUCKETS[client_ip] = bucket


class RegisterPayload(BaseModel):
    name: str
    email: str
    password: str
    plan: Optional[str] = "free"


class LoginPayload(BaseModel):
    email: str
    password: str


def reset_session_for_fresh_login(user_id: Optional[int] = None):
    """Clear previous user's local session files and restore the logged-in user's Neon-saved portal sessions."""
    try:
        reset_platform_session_state("all", delete_from_db=False)
    except Exception:
        pass
    if user_id:
        try:
            restore_user_platform_sessions_from_db(user_id)
        except Exception:
            pass
    try:
        clear_dashboard_jobs()
    except Exception:
        pass
    try:
        log_file = LOGS_DIR / "agent.log"
        if log_file.exists():
            with open(log_file, "w", encoding="utf-8") as f:
                f.write("")
    except Exception:
        pass


from backend.app.services.cloud_client import is_cloud_mode, cloud_request


@router.post("/register")
async def register_endpoint(payload: RegisterPayload, request: Request, response: Response):
    _check_auth_rate_limit(request)
    if is_cloud_mode():
        data = cloud_request("POST", "/api/auth/register", json_body=payload.model_dump())
        token = data.get("token", "")
        if token:
            response.set_cookie(
                key="session_token",
                value=token,
                httponly=True,
                secure=(ENV == "production"),
                max_age=14 * 86400,
                samesite="lax"
            )
        return data

    try:
        success, msg, user, token = register_new_user(
            name=payload.name,
            email=payload.email,
            password=payload.password,
            plan_id=payload.plan or "free"
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Authentication database unavailable: {e}")
    if not success or not user:
        raise HTTPException(status_code=400, detail=msg)

    # Local desktop session persistence & reset (disabled in multi-user production)
    if ENV != "production":
        save_active_user_session(user, token)
        reset_session_for_fresh_login(user.get("id"))

    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=(ENV == "production"),
        max_age=14 * 86400,
        samesite="lax"
    )
    return {
        "success": True,
        "message": msg,
        "user": user,
        "token": token,
        "redirect": "/"
    }


@router.post("/login")
async def login_endpoint(payload: LoginPayload, request: Request, response: Response):
    _check_auth_rate_limit(request)
    if is_cloud_mode():
        data = cloud_request("POST", "/api/auth/login", json_body=payload.model_dump())
        token = data.get("token", "")
        if token:
            response.set_cookie(
                key="session_token",
                value=token,
                httponly=True,
                secure=(ENV == "production"),
                max_age=14 * 86400,
                samesite="lax"
            )
        return data

    try:
        success, msg, user, token = login_user(email=payload.email, password=payload.password)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Authentication database unavailable: {e}")
    if not success or not user:
        raise HTTPException(status_code=401, detail=msg)

    # Local desktop session persistence & reset (disabled in multi-user production)
    if ENV != "production":
        save_active_user_session(user, token)
        reset_session_for_fresh_login(user.get("id"))

    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=(ENV == "production"),
        max_age=14 * 86400,
        samesite="lax"
    )
    return {
        "success": True,
        "message": msg,
        "user": user,
        "token": token,
        "redirect": "/"
    }


@router.get("/me")
async def get_me_endpoint(request: Request):
    if is_cloud_mode():
        return cloud_request("GET", "/api/auth/me", request=request)

    user = get_current_user_optional(request)
    if not user:
        return {
            "authenticated": False,
            "user": None,
            "entitlement": None,
            "message": "User not authenticated. Please sign in or register."
        }

    profile = get_current_user_profile(user["id"])
    return {
        "authenticated": True,
        "user": profile,
        "entitlement": profile.get("entitlement", {}) if profile else {},
        "isLocalDev": False
    }


@router.post("/logout")
async def logout_endpoint(response: Response):
    if not is_cloud_mode():
        clear_active_user_session()
    response.delete_cookie("session_token")
    return {"success": True, "message": "Successfully logged out."}


@router.delete("/me")
async def delete_account_endpoint(response: Response, user: Dict[str, Any] = Depends(require_authenticated_user)):
    """DPDP Act 2023 Right to Erasure: permanently delete user account and active session."""
    if is_cloud_mode():
        raise HTTPException(status_code=501, detail="Account deletion must be processed on the primary API host.")
    delete_user(user["id"])
    clear_active_user_session()
    response.delete_cookie("session_token")
    return {"success": True, "message": "Account and associated profile deleted successfully."}

