"""
Backend Platform Service: Manages interactive human login triggers, cookies, and session status.
"""
import sys
import threading
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional

from ..core.config import REPO_ROOT, SESSIONS_DIR
from ..core.logging import setup_logger
from shared.constants import SUPPORTED_PLATFORMS, PLATFORM_DISPLAY_NAMES, REMOTE_PLATFORMS

logger = setup_logger("platform_service")
_RESTORED_FOR_USERS: set = set()


def restore_user_platform_sessions_from_db(user_id: Optional[int]) -> List[str]:
    """Restore saved platform session JSONs from Neon Postgres to local storage/data/sessions/."""
    if not user_id:
        return []
    restored = []
    try:
        from backend.app.database.neon_pg import is_neon_enabled, pg_get_platform_sessions
        if not is_neon_enabled():
            return []
        sessions_map = pg_get_platform_sessions(user_id)
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        for p_code, raw_json in sessions_map.items():
            if not raw_json or len(raw_json) <= 50:
                continue
            target = SESSIONS_DIR / f"{p_code}.json"
            if not target.exists() or target.stat().st_size <= 50:
                target.write_text(raw_json, encoding="utf-8")
                restored.append(p_code)
        if restored:
            logger.info(f"Restored {len(restored)} platform session(s) from Neon for user {user_id}: {restored}")
    except Exception as e:
        logger.warning(f"Could not restore platform sessions from Neon: {e}")
    return restored


def get_platform_connectivity_status(user_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Check connectivity and session status for all supported job platforms."""
    if user_id and user_id not in _RESTORED_FOR_USERS:
        _RESTORED_FOR_USERS.add(user_id)
        restore_user_platform_sessions_from_db(user_id)

    status_list = []
    for p in SUPPORTED_PLATFORMS:
        session_file = SESSIONS_DIR / f"{p}.json"
        is_connected = session_file.exists() and session_file.stat().st_size > 50
        size_bytes = session_file.stat().st_size if session_file.exists() else 0
        status_list.append({
            "code": p,
            "name": PLATFORM_DISPLAY_NAMES.get(p, p.capitalize()),
            "displayName": PLATFORM_DISPLAY_NAMES.get(p, p.capitalize()),
            "category": "remote" if p in REMOTE_PLATFORMS else "available",
            "isRemote": p in REMOTE_PLATFORMS,
            "connected": is_connected,
            "sessionSize": size_bytes,
            "sessionFile": f"data/sessions/{p}.json"
        })
    return status_list


def launch_platform_login_interactive(platform: str) -> Dict[str, Any]:
    """Launch visible browser for interactive manual platform login."""
    p_code = platform.lower().strip()
    if p_code not in SUPPORTED_PLATFORMS:
        raise ValueError(f"Unsupported platform: {platform}")

    display_name = PLATFORM_DISPLAY_NAMES.get(p_code, p_code.capitalize())

    # Launch dedicated visible console process for manual login
    python_exe = sys.executable
    cmd = [python_exe, "-m", "agent.browser_automation.auth", "login", p_code]
    creationflags = 0
    if sys.platform == "win32":
        creationflags = subprocess.CREATE_NEW_CONSOLE

    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(REPO_ROOT),
            creationflags=creationflags
        )
        logger.info(f"[{p_code}] Launched interactive login console for {display_name} [PID: {proc.pid}]")
        return {
            "success": True,
            "platform": p_code,
            "displayName": display_name,
            "pid": proc.pid,
            "message": f"Interactive login browser launched for {display_name}. Complete login in the Chrome window."
        }
    except Exception as e:
        logger.warning(f"Failed to spawn console subprocess for {p_code}: {e}, falling back to background thread")
        def _login_worker():
            try:
                from playwright.sync_api import sync_playwright
                from agent.browser_automation.auth import login_platform_interactive
                with sync_playwright() as p:
                    login_platform_interactive(p, platform=p_code)
            except Exception as err:
                logger.error(f"[{p_code}] Login thread error: {err}", exc_info=True)

        thread = threading.Thread(target=_login_worker, daemon=True, name=f"LoginThread-{p_code}")
        thread.start()
        return {
            "success": True,
            "platform": p_code,
            "displayName": display_name,
            "message": f"Interactive login browser launched for {display_name}. Complete login in the Chrome window."
        }



def reset_platform_session_state(platform: str = "all", user_id: Optional[int] = None, delete_from_db: bool = True) -> Dict[str, Any]:
    """Reset persistent session files and optionally remove saved sessions from Neon Postgres."""
    p_code = platform.lower().strip()
    deleted = []

    if p_code == "all":
        if SESSIONS_DIR.exists():
            for f in SESSIONS_DIR.glob("*.json"):
                try:
                    f.unlink()
                    deleted.append(f.name)
                except Exception as e:
                    logger.warning(f"Failed to delete session file {f}: {e}")
        legacy = SESSIONS_DIR.parent / "session.json"
        if legacy.exists():
            try:
                legacy.unlink()
                deleted.append("session.json")
            except Exception:
                pass
    else:
        target = SESSIONS_DIR / f"{p_code}.json"
        if target.exists():
            try:
                target.unlink()
                deleted.append(target.name)
            except Exception as e:
                logger.warning(f"Failed to delete session file {target}: {e}")

    if delete_from_db and user_id:
        try:
            from backend.app.database.neon_pg import is_neon_enabled, pg_delete_platform_session
            if is_neon_enabled():
                pg_delete_platform_session(user_id=user_id, platform=p_code)
        except Exception as e:
            logger.warning(f"Could not delete platform session from Neon: {e}")

    return {
        "success": True,
        "platform": p_code,
        "deletedSessions": deleted
    }

