"""
Agent-Backend Communication Protocol and API Contract.
"""
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class AgentRunPayload(BaseModel):
    action: str = Field(default="run", description="Execution mode: run, scrape, rank, apply")
    sites: Optional[List[str]] = Field(default=None, description="Target platforms list")
    dry_run: bool = Field(default=False, description="Stealth preview mode without final submission")


class AgentStatusResponse(BaseModel):
    is_running: bool
    current_action: Optional[str] = None
    started_at: Optional[str] = None
    pid: Optional[int] = None
    exit_code: Optional[int] = None


class PlatformStatus(BaseModel):
    name: str
    display_name: str
    connected: bool
    session_file: str
    session_size: int = 0


# Semantic aliases for protocol consumers
AgentRunRequest = AgentRunPayload
AgentRunResponse = AgentStatusResponse

