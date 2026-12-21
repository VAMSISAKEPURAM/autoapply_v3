"""
Backend Agent Execution Routes: Trigger, monitor, and abort autonomous agent actions.
"""
from fastapi import APIRouter, HTTPException, Query, Depends, Request
from typing import Dict, Any, Optional, List
from pydantic import BaseModel

from backend.app.api.dependencies.auth_dep import require_authenticated_user

from backend.app.services.agent_service import (
    get_agent_status,
    start_agent_run,
    stop_agent_run,
    get_agent_recent_logs
)

from backend.app.services.platform_service import get_platform_connectivity_status

router = APIRouter(tags=["Agent Control"])


class RunAgentPayload(BaseModel):
    action: str = "run"
    sites: Optional[List[str]] = None
    dry_run: bool = False


@router.get("/api/status")
@router.get("/api/agent/status")
async def get_status_endpoint(user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Retrieve real-time agent process state and engine status."""
    agent_st = get_agent_status()
    platforms_st = get_platform_connectivity_status(user_id=user.get("id"))
    try:
        from agent.workflows.scheduler import get_scheduler_status
        sched_st = get_scheduler_status()
    except Exception:
        sched_st = {"isRunning": False, "intervalHours": 1, "currentCycleStatus": "idle"}

    engine_st = {
        "isRunning": bool(agent_st.get("is_running", False)),
        "currentAction": agent_st.get("current_action"),
        "startedAt": agent_st.get("started_at"),
        "pid": agent_st.get("pid"),
        "exitCode": agent_st.get("exit_code"),
    }

    return {
        "is_running": agent_st.get("is_running", False),
        "current_action": agent_st.get("current_action"),
        "started_at": agent_st.get("started_at"),
        "pid": agent_st.get("pid"),
        "exit_code": agent_st.get("exit_code"),
        "engine": engine_st,
        "platforms": platforms_st,
        "scheduler": sched_st,
    }


@router.post("/api/agent/run")
async def run_agent_endpoint(payload: RunAgentPayload, request: Request, user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Trigger background execution of the AI Agent (run, scrape, rank, apply)."""
    token = request.cookies.get("session_token")
    if not token:
        auth_h = request.headers.get("Authorization", "")
        if auth_h.startswith("Bearer "):
            token = auth_h.split(" ", 1)[1].strip()
    try:
        result = start_agent_run(
            action=payload.action,
            sites=payload.sites,
            dry_run=payload.dry_run,
            session_token=token,
        )
        return {
            "success": True,
            "message": f"Autonomous agent initiated for action '{payload.action}'",
            "agent": result
        }
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/api/agent/stop")
async def stop_agent_endpoint(user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Immediately stop running agent subprocess."""
    stopped = stop_agent_run()
    return {
        "success": stopped,
        "message": "Agent execution halted." if stopped else "No active agent process was running."
    }


@router.get("/api/logs")
@router.get("/api/agent/logs")
async def get_logs_endpoint(
    lines: int = Query(default=100, ge=10, le=1000),
    user: Dict[str, Any] = Depends(require_authenticated_user)
):
    """Retrieve recent lines from centralized agent execution logs."""
    return {"logs": get_agent_recent_logs(lines=lines)}
