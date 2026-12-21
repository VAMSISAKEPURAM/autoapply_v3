"""
Backend Platform Routes: Platform connection switches, interactive logins, and session resets.
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, Optional

from backend.app.api.dependencies.auth_dep import require_authenticated_user
from backend.app.services.platform_service import (
    get_platform_connectivity_status,
    launch_platform_login_interactive,
    reset_platform_session_state
)

router = APIRouter(prefix="/api/platforms", tags=["Platforms"])


@router.get("")
async def list_platforms_endpoint(user: Dict[str, Any] = Depends(require_authenticated_user)):
    """List all supported platforms with connection status."""
    return {"platforms": get_platform_connectivity_status(user_id=user.get("id"))}


@router.post("/login/{platform}")
async def trigger_platform_login_endpoint(platform: str, user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Launch visible browser for interactive manual login on target platform."""
    try:
        return launch_platform_login_interactive(platform)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reset")
async def reset_platform_session_endpoint(payload: Optional[Dict[str, str]] = None, user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Clear session cookies and storage state for a platform or all platforms."""
    platform = payload.get("platform", "all") if payload else "all"
    return reset_platform_session_state(platform, user_id=user.get("id"), delete_from_db=True)


