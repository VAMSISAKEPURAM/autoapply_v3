"""
Backend Platform Service: Manages interactive human login triggers, cookies, and session status.
"""
import sys
import threading
import subprocess
from pathlib import Path
from typing import Dict, Any, List

from ..core.config import REPO_ROOT, SESSIONS_DIR
from ..core.logging import setup_logger
from shared.constants import SUPPORTED_PLATFORMS, PLATFORM_DISPLAY_NAMES

logger = setup_logger("platform_service")


def get_platform_connectivity_status() -> List[Dict[str, Any]]:
    """Check connectivity and session status for all supported job platforms."""
    status_list = []
    for p in SUPPORTED_PLATFORMS:
        session_file = SESSIONS_DIR / f"{p}.json"
        is_connected = session_file.exists() and session_file.stat().st_size > 50
        size_bytes = session_file.stat().st_size if session_file.exists() else 0
        status_list.append({
            "code": p,
            "name": PLATFORM_DISPLAY_NAMES.get(p, p.capitalize()),
            "displayName": PLATFORM_DISPLAY_NAMES.get(p, p.capitalize()),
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



def reset_platform_session_state(platform: str = "all") -> Dict[str, Any]:
    """Reset persistent session files and browser cache."""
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

    return {
        "success": True,
        "platform": p_code,
        "deletedSessions": deleted
    }

