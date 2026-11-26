"""
Agent Memory & Runtime State Store.
Tracks execution states, temporary cache, and active run status.
"""
import time
from typing import Dict, Any, Optional


class AgentMemory:
    """Thread-safe in-memory store for tracking real-time agent execution state."""

    def __init__(self):
        self._state: Dict[str, Any] = {
            "is_running": False,
            "action": None,
            "started_at": None,
            "current_step": None,
            "jobs_discovered": 0,
            "jobs_scored": 0,
            "jobs_applied": 0,
            "last_error": None
        }

    def start_run(self, action: str):
        self._state["is_running"] = True
        self._state["action"] = action
        self._state["started_at"] = time.time()
        self._state["current_step"] = "initializing"
        self._state["last_error"] = None

    def update_step(self, step: str, **kwargs):
        self._state["current_step"] = step
        for k, v in kwargs.items():
            self._state[k] = v

    def finish_run(self, error: Optional[str] = None):
        self._state["is_running"] = False
        self._state["current_step"] = "completed" if not error else "failed"
        self._state["last_error"] = error

    def get_state(self) -> Dict[str, Any]:
        return dict(self._state)


# Global singleton instance
memory = AgentMemory()

