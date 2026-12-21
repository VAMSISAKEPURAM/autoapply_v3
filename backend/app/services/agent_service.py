"""
Backend Agent Service: Manages AI Agent process lifecycle, real-time logging, and execution control.
"""
import sys
import os
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, List

from ..core.config import REPO_ROOT, LOGS_DIR
from ..core.logging import setup_logger

logger = setup_logger("agent_service")
IST = timezone(timedelta(hours=5, minutes=30))

agent_process: Optional[subprocess.Popen] = None
agent_state: Dict[str, Any] = {
    "is_running": False,
    "current_action": None,
    "started_at": None,
    "pid": None,
    "exit_code": None
}


def get_agent_status() -> Dict[str, Any]:
    """Get current AI Agent execution status and process health."""
    global agent_process, agent_state
    if agent_process is not None:
        ret = agent_process.poll()
        if ret is not None:
            agent_state["is_running"] = False
            agent_state["exit_code"] = ret
            agent_state["current_action"] = None
            agent_process = None
        else:
            agent_state["is_running"] = True
    return dict(agent_state)


def start_agent_run(
    action: str = "run",
    sites: Optional[List[str]] = None,
    dry_run: bool = False,
    session_token: Optional[str] = None,
) -> Dict[str, Any]:
    """Launch the AI Agent in background as an asynchronous execution process."""
    global agent_process, agent_state
    current_status = get_agent_status()
    if current_status["is_running"]:
        raise RuntimeError("An autonomous agent execution task is already active.")

    python_exe = sys.executable
    cmd = [python_exe, "-u", "-m", "agent.main", action]

    if sites and isinstance(sites, list) and len(sites) > 0:
        cmd.extend(["--sites", ",".join(sites)])
    if dry_run:
        cmd.append("--dry-run")

    log_file = LOGS_DIR / "agent.log"
    log_fp = open(log_file, "a", encoding="utf-8")

    try:
        proc_env = os.environ.copy()
        proc_env["PYTHONIOENCODING"] = "utf-8"
        proc_env["PYTHONUTF8"] = "1"
        if session_token:
            proc_env["AGENT_SESSION_TOKEN"] = session_token
        proc = subprocess.Popen(
            cmd,
            cwd=str(REPO_ROOT),
            stdout=log_fp,
            stderr=subprocess.STDOUT,
            shell=False,
            env=proc_env,
        )
        agent_process = proc
        agent_state = {
            "is_running": True,
            "current_action": action,
            "started_at": datetime.now(IST).strftime("%I:%M:%S %p"),
            "pid": proc.pid,
            "exit_code": None
        }
        logger.info(f"Spawned AI Agent process [PID: {proc.pid}] for action '{action}'")
        return dict(agent_state)
    except Exception as e:
        log_fp.close()
        logger.error(f"Failed to start AI Agent: {e}", exc_info=True)
        raise RuntimeError(f"Failed to launch AI Agent: {e}")


def stop_agent_run() -> bool:
    """Terminate currently running AI Agent process."""
    global agent_process, agent_state
    if agent_process is not None and agent_process.poll() is None:
        try:
            agent_process.terminate()
            agent_process.wait(timeout=3)
            logger.info("AI Agent process terminated gracefully.")
        except Exception:
            agent_process.kill()
            logger.warning("AI Agent process killed forcefully.")

        agent_state["is_running"] = False
        agent_state["current_action"] = None
        agent_process = None
        return True
    return False


def get_agent_recent_logs(lines: int = 100) -> List[str]:
    """Retrieve last N lines from the centralized agent log file."""
    log_file = LOGS_DIR / "agent.log"
    if not log_file.exists():
        return ["[SYSTEM] No log output generated yet."]
    try:
        with open(log_file, "r", encoding="utf-8", errors="replace") as f:
            all_lines = f.readlines()
            return [line.rstrip() for line in all_lines[-lines:]]
    except Exception as e:
        return [f"[ERROR] Failed to read logs: {e}"]

