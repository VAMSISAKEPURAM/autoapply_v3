"""
Tests for permanent resume persistence, review capabilities, and fresh login dashboard resets.
"""
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services.config_service import (
    get_resume_content,
    get_candidate_settings,
    parse_and_save_uploaded_resume
)
from backend.app.services.platform_service import (
    get_platform_connectivity_status,
    reset_platform_session_state
)
from backend.app.database.db import get_summary_stats, upsert_job
from agent.browser_automation.utils import SESSIONS_DIR


def test_resume_permanent_persistence_and_api():
    """Verify resume text and metadata persist across API calls until new upload."""
    client = TestClient(app)

    resume_text = """
    SAKEPURAM VAMSI
    Email: vamsidatascientist7@gmail.com
    Phone: +91 7794048135
    Experience: 3 years
    Skills: Python, Machine Learning, Deep Learning, Generative AI, LLMs, FastAPI, PyTorch
    """
    res_upload = parse_and_save_uploaded_resume(resume_text.encode("utf-8"), "Vamsi_Resume.txt")
    assert res_upload["success"] is True

    # 1. API GET /api/resume returns both content, text, and metadata
    res = client.get("/api/resume")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "SAKEPURAM VAMSI" in data["content"]
    assert "SAKEPURAM VAMSI" in data["text"]
    assert "metadata" in data
    assert "Python" in data["metadata"]["skills"]

    # 2. settings.yaml candidate details stay intact
    cfg = get_candidate_settings()
    assert cfg["candidate"]["name"] == "SAKEPURAM VAMSI"
    assert "Python" in cfg["candidate"]["skills"]


def test_fresh_login_clears_portal_sessions_and_dashboard():
    """Verify that logging in freshly resets portal sessions and starts the dashboard with clean 0 state."""
    client = TestClient(app)

    # Simulate an old session file on disk
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    fake_session = SESSIONS_DIR / "naukri.json"
    fake_session.write_text('{"cookies": [{"name": "fake", "value": "123"}]}', encoding="utf-8")
    assert fake_session.exists()

    # Simulate an old job record in DB
    upsert_job({
        "url": "https://test.com/job/test-fresh-login",
        "title": "Old Discovered Role",
        "company": "Old Corp",
        "platform": "naukri",
        "status": "discovered"
    })

    # Register/Login a user
    import time
    unique_email = f"fresh_user_{int(time.time())}@example.com"
    res_login = client.post("/api/auth/register", json={
        "name": "Fresh User",
        "email": unique_email,
        "password": "Password123!",
        "plan": "free"
    })
    assert res_login.status_code == 200

    # 1. Platform sessions must be reset (all disconnected)
    platforms = get_platform_connectivity_status()
    for p in platforms:
        assert p["connected"] is False, f"Platform {p['code']} should not be connected on fresh login"

    # 2. Dashboard stats must be 0
    stats = get_summary_stats()
    assert stats["total"] == 0, f"Expected 0 jobs on fresh login, got {stats['total']}"
