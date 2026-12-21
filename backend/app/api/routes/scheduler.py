"""
Backend Scheduler Routes: Monitor and control background 24/7 scheduler daemon.
"""
from fastapi import APIRouter, Depends
from typing import Dict, Any

from backend.app.api.dependencies.auth_dep import require_authenticated_user
from agent.workflows.scheduler import (
    get_scheduler_status,
    start_background_scheduler,
    stop_background_scheduler,
    trigger_cycle_now
)

router = APIRouter(prefix="/api/scheduler", tags=["Scheduler"])


@router.get("/status")
async def get_scheduler_status_endpoint(user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Get status of autonomous background scheduler daemon."""
    return get_scheduler_status()


@router.post("/start")
async def start_scheduler_endpoint(user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Start background scheduler loop."""
    started = start_background_scheduler()
    return {
        "success": started,
        "message": "Scheduler daemon started." if started else "Scheduler already running.",
        "scheduler": get_scheduler_status()
    }


@router.post("/stop")
async def stop_scheduler_endpoint(user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Stop background scheduler loop."""
    stopped = stop_background_scheduler()
    return {
        "success": stopped,
        "message": "Scheduler daemon stopped.",
        "scheduler": get_scheduler_status()
    }


@router.post("/trigger")
async def trigger_cycle_endpoint(user: Dict[str, Any] = Depends(require_authenticated_user)):
    """Immediately trigger one full execution cycle in background."""
    triggered = trigger_cycle_now()
    return {
        "success": triggered,
        "message": "Agent cycle triggered in background." if triggered else "A cycle is already in progress.",
        "scheduler": get_scheduler_status()
    }


