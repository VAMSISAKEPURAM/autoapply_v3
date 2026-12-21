"""
Backend Auth Dependencies: Extracts and validates session tokens from cookies or Authorization header.
"""
from fastapi import Request, HTTPException, Depends
from typing import Optional, Dict, Any

from backend.app.core.config import ENV
from backend.app.core.security import verify_session_token
from backend.app.database.db import get_user_by_id, get_or_create_dev_user


def get_current_user_optional(request: Request) -> Optional[Dict[str, Any]]:
    """Get authenticated user from cookie, header, or Cloud API (with local fallback only in non-cloud mode)."""
    from backend.app.services.cloud_client import is_cloud_mode, cloud_request

    if is_cloud_mode():
        try:
            me = cloud_request("GET", "/api/auth/me", request=request)
            if me.get("authenticated") and me.get("user"):
                return me["user"]
        except HTTPException:
            return None
        return None

    token = request.cookies.get("session_token")
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1]

    if token:
        valid, data = verify_session_token(token)
        if valid and data:
            user = get_user_by_id(data["uid"])
            if user:
                return user

    # Check local active session file (only for non-production local single-user desktop mode)
    if ENV != "production":
        from backend.app.services.auth_service import get_active_user_session
        active = get_active_user_session()
        if active and "id" in active:
            user = get_user_by_id(active["id"])
            if user:
                return user

    return None


def require_authenticated_user(request: Request) -> Dict[str, Any]:
    """Ensure request is authenticated via cookie, Authorization header, or active desktop session."""
    user = get_current_user_optional(request)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please sign in or register at /landing."
        )
    return user


def get_current_user_or_dev(request: Request) -> Dict[str, Any]:
    """Get authenticated user, or fallback to default local desktop user only in non-production mode."""
    user = get_current_user_optional(request)
    if user:
        return user
    if ENV == "production":
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please sign in or register at /landing."
        )
    return get_or_create_dev_user()

