"""
Backend Auth Routes: Account registration, email/password login, profile retrieval, logout.
"""
from fastapi import APIRouter, Request, HTTPException, Response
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
from backend.app.services.platform_service import reset_platform_session_state
from backend.app.api.dependencies.auth_dep import get_current_user_optional, get_current_user_or_dev
from backend.app.database.db import get_user_entitlement, clear_dashboard_jobs
from backend.app.core.config import LOGS_DIR

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterPayload(BaseModel):
    name: str
    email: str
    password: str
    plan: Optional[str] = "free"


class LoginPayload(BaseModel):
    email: str
    password: str


def reset_session_for_fresh_login():
    """Ensure every new login starts freshly: portal sessions reset, dashboard empty, logs fresh."""
    try:
        reset_platform_session_state("all")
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
async def register_endpoint(payload: RegisterPayload, response: Response):
    if is_cloud_mode():
        data = cloud_request("POST", "/api/auth/register", json_body=payload.model_dump())
        token = data.get("token", "")
        if token:
            response.set_cookie(key="session_token", value=token, httponly=True, max_age=14 * 86400, samesite="lax")
        return data

    success, msg, user, token = register_new_user(
        name=payload.name,
        email=payload.email,
        password=payload.password,
        plan_id=payload.plan or "free"
    )
    if not success or not user:
        raise HTTPException(status_code=400, detail=msg)

    # Persist active desktop session
    save_active_user_session(user, token)
    reset_session_for_fresh_login()

    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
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
async def login_endpoint(payload: LoginPayload, response: Response):
    if is_cloud_mode():
        data = cloud_request("POST", "/api/auth/login", json_body=payload.model_dump())
        token = data.get("token", "")
        if token:
            response.set_cookie(key="session_token", value=token, httponly=True, max_age=14 * 86400, samesite="lax")
        return data

    success, msg, user, token = login_user(email=payload.email, password=payload.password)
    if not success or not user:
        raise HTTPException(status_code=401, detail=msg)

    # Persist active desktop session
    save_active_user_session(user, token)
    reset_session_for_fresh_login()

    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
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

