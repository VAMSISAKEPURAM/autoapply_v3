"""
Shared Data Models and Type Definitions.
"""
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class JobRecord:
    id: Optional[int]
    platform: str
    title: str
    company: str
    location: str
    experience: str
    salary: Optional[str] = None
    url: str = ""
    job_id_on_platform: Optional[str] = None
    relevance_score: float = 0.0
    status: str = "scraped"
    reason: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


@dataclass
class AgentRunRequest:
    action: str = "run"  # "run", "scrape", "rank", "apply"
    sites: Optional[List[str]] = None
    dry_run: bool = False
    user_id: int = 1

