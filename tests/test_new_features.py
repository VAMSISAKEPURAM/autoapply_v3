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
    """Verify resume text and metadata persist across API calls until new upload (restoring user files)."""
    from pathlib import Path
    from agent.utils.utils import CONFIG_DIR, RESUMES_DIR, DATA_DIR

    backups = {}
    for p in (
        RESUMES_DIR / "resume.txt",
        CONFIG_DIR / "resume.txt",
        CONFIG_DIR / "settings.yaml",
        DATA_DIR / "active_user.json",
    ):
        backups[p] = p.read_bytes() if p.exists() else None

    try:
        client = TestClient(app)
        import time
        reg = client.post("/api/auth/register", json={
            "name": "Resume Test User",
            "email": f"resume_persist_{int(time.time() * 1000)}@example.com",
            "password": "Password123!",
            "plan": "free"
        })
        assert reg.status_code == 200
        token = reg.json().get("token")
        client.headers.update({"Authorization": f"Bearer {token}"})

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
    finally:
        for p, raw in backups.items():
            if raw is not None:
                p.write_bytes(raw)
            elif p.exists():
                p.unlink()


def test_fresh_login_clears_portal_sessions_and_dashboard():
    """Verify that logging in freshly resets portal sessions and starts the dashboard with clean 0 state (isolated)."""
    import shutil, tempfile
    from pathlib import Path
    from agent.utils.utils import DATA_DIR

    tmp_dir = Path(tempfile.mkdtemp())
    db_path = DATA_DIR / "agent.db"
    active_user_path = DATA_DIR / "active_user.json"
    saved_sessions = tmp_dir / "sessions"
    if SESSIONS_DIR.exists():
        shutil.copytree(SESSIONS_DIR, saved_sessions)
    if db_path.exists():
        shutil.copy2(db_path, tmp_dir / "agent.db")
    if active_user_path.exists():
        shutil.copy2(active_user_path, tmp_dir / "active_user.json")

    try:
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
    finally:
        if SESSIONS_DIR.exists():
            shutil.rmtree(SESSIONS_DIR, ignore_errors=True)
        if saved_sessions.exists():
            shutil.copytree(saved_sessions, SESSIONS_DIR)
        if (tmp_dir / "agent.db").exists():
            shutil.copy2(tmp_dir / "agent.db", db_path)
        if (tmp_dir / "active_user.json").exists():
            shutil.copy2(tmp_dir / "active_user.json", active_user_path)
        shutil.rmtree(tmp_dir, ignore_errors=True)
