"""
End-to-End Frontend-Backend Integration Audit Test Suite for AutoApply AI.
Tests SPA routing, authentication, resume & profile config, all 6 platforms,
agent & scheduler controls (safely mocked subprocesses), jobs & Excel export,
and Razorpay order + verification flows.
"""
import io
import time
from unittest.mock import patch, MagicMock
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.config_service import get_candidate_settings, update_candidate_settings, get_resume_content, update_resume_content
from backend.app.database.db import get_db_connection

client = TestClient(app)


@pytest.fixture(scope="module")
def backup_config_and_resume():
    """Preserve candidate settings.yaml and resume.txt across tests."""
    orig_cfg = get_candidate_settings()
    orig_resume = get_resume_content()
    yield
    update_candidate_settings(orig_cfg)
    update_resume_content(orig_resume)


def test_spa_routes_serve_react_bundle():
    spa_routes = [
        "/",
        "/landing",
        "/features",
        "/how-it-works",
        "/tutorials",
        "/pricing",
        "/faq",
        "/login",
        "/register",
        "/checkout",
        "/app",
        "/app/overview",
        "/app/profile",
        "/app/platforms",
        "/app/automation",
        "/app/jobs",
        "/app/analytics",
        "/app/settings",
        "/app/subscription",
    ]
    for route in spa_routes:
        resp = client.get(route)
        assert resp.status_code == 200, f"Route {route} failed with {resp.status_code}"
        assert '<div id="root"></div>' in resp.text


def test_health_and_plans():
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    p = client.get("/api/plans")
    assert p.status_code == 200
    plans = p.json()["plans"]
    plan_ids = {pl["id"] for pl in plans}
    assert {"free", "pro"}.issubset(plan_ids)


def test_auth_register_login_me_logout_journey():
    unique_email = f"audit_{int(time.time() * 1000)}@example.com"
    password = "AuditPassword123"

    # 1. Register
    reg = client.post(
        "/api/auth/register",
        json={"name": "Audit Candidate", "email": unique_email, "password": password, "plan": "free"},
    )
    assert reg.status_code == 200
    assert reg.json()["success"] is True

    # 2. Me (authenticated via cookie)
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["authenticated"] is True
    assert me.json()["user"]["email"] == unique_email

    # 3. Invalid login
    bad = client.post("/api/auth/login", json={"email": unique_email, "password": "wrongpassword"})
    assert bad.status_code == 401

    # 4. Valid login
    good = client.post("/api/auth/login", json={"email": unique_email, "password": password})
    assert good.status_code == 200
    assert good.json()["success"] is True

    # 5. Logout
    out = client.post("/api/auth/logout")
    assert out.status_code == 200
    assert out.json()["success"] is True

    me_after = client.get("/api/auth/me")
    assert me_after.status_code == 200
    assert me_after.json()["authenticated"] is False


def test_resume_and_config_persistence(backup_config_and_resume):
    unique_email = f"resume_{int(time.time() * 1000)}@example.com"
    client.post("/api/auth/register", json={"name": "Resume Tester", "email": unique_email, "password": "Password123", "plan": "free"})

    # Upload TXT resume
    sample_resume = b"Jane Doe\njane.doe@example.com\n+91 9876543210\n4 years experience in Python, FastAPI, React, SQL."
    up = client.post(
        "/api/resume/upload",
        files={"file": ("sample_resume.txt", io.BytesIO(sample_resume), "text/plain")},
    )
    assert up.status_code == 200
    assert up.json()["success"] is True
    assert "Python" in up.json()["text"]

    # Manual resume text save
    save_res = client.post("/api/resume", json={"content": "Updated Resume Content with PyTorch and LLMs"})
    assert save_res.status_code == 200
    assert save_res.json()["success"] is True

    get_res = client.get("/api/resume")
    assert get_res.status_code == 200
    assert "PyTorch" in get_res.json()["content"]

    # Config get & save
    cfg = client.get("/api/config").json()
    cfg.setdefault("candidate", {})["notice_period_days"] = 30
    save_cfg = client.post("/api/config", json=cfg)
    assert save_cfg.status_code == 200
    assert client.get("/api/config").json()["candidate"]["notice_period_days"] == 30

    client.post("/api/auth/logout")


def test_all_six_platforms_status_login_and_reset():
    unique_email = f"plat_{int(time.time() * 1000)}@example.com"
    client.post("/api/auth/register", json={"name": "Platform Tester", "email": unique_email, "password": "Password123", "plan": "free"})

    res = client.get("/api/platforms")
    assert res.status_code == 200
    platforms = res.json()["platforms"]
    codes = [p["code"] for p in platforms]
    for expected in ["naukri", "linkedin", "indeed", "foundit", "shine", "instahyre"]:
        assert expected in codes

    # Mock Popen so no real browser pops up during automated CI test
    with patch("backend.app.services.platform_service.subprocess.Popen") as mock_popen:
        mock_proc = MagicMock()
        mock_proc.pid = 99999
        mock_popen.return_value = mock_proc

        for code in ["naukri", "linkedin", "indeed", "foundit", "shine", "instahyre"]:
            login_resp = client.post(f"/api/platforms/login/{code}")
            assert login_resp.status_code == 200
            assert login_resp.json()["success"] is True
            assert login_resp.json()["platform"] == code

            reset_resp = client.post("/api/platforms/reset", json={"platform": code})
            assert reset_resp.status_code == 200
            assert reset_resp.json()["success"] is True

    client.post("/api/auth/logout")


def test_agent_controls_and_scheduler():
    unique_email = f"agent_{int(time.time() * 1000)}@example.com"
    client.post("/api/auth/register", json={"name": "Agent Tester", "email": unique_email, "password": "Password123", "plan": "pro"})

    with patch("backend.app.services.agent_service.subprocess.Popen") as mock_popen:
        mock_proc = MagicMock()
        mock_proc.pid = 88888
        mock_proc.poll.return_value = None
        mock_popen.return_value = mock_proc

        for action in ["run", "scrape", "rank", "apply"]:
            run_resp = client.post("/api/agent/run", json={"action": action})
            assert run_resp.status_code == 200
            assert run_resp.json()["success"] is True

            stop_resp = client.post("/api/agent/stop")
            assert stop_resp.status_code == 200
            assert stop_resp.json()["success"] is True

    logs_resp = client.get("/api/agent/logs?lines=50")
    assert logs_resp.status_code == 200
    assert isinstance(logs_resp.json()["logs"], list)

    # Scheduler
    with patch("backend.app.api.routes.scheduler.start_background_scheduler", return_value=True), \
         patch("backend.app.api.routes.scheduler.trigger_cycle_now", return_value=True), \
         patch("backend.app.api.routes.scheduler.stop_background_scheduler", return_value=True):
        assert client.post("/api/scheduler/start").json()["success"] is True
        assert client.post("/api/scheduler/trigger").json()["success"] is True
        assert client.post("/api/scheduler/stop").json()["success"] is True

    client.post("/api/auth/logout")


def test_jobs_stats_status_update_and_excel_export():
    # Seed a temporary test job record, test filtering & status update, then clean up
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO jobs (platform, title, company, location, url, status, relevance_score) VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("linkedin", "Audit AI Engineer", "AuditCorp", "Remote", f"https://example.com/job/{int(time.time()*1000)}", "Discovered", 88),
        )
        job_id = cur.lastrowid
        conn.commit()

    try:
        jobs_res = client.get("/api/jobs?platform=linkedin&min_score=80&search=Audit")
        assert jobs_res.status_code == 200
        assert any(j["id"] == job_id for j in jobs_res.json()["jobs"])

        upd = client.post(f"/api/jobs/{job_id}/status", json={"status": "Applied"})
        assert upd.status_code == 200
        assert upd.json()["status"] == "Applied"

        stats_res = client.get("/api/stats")
        assert stats_res.status_code == 200
        assert stats_res.json()["total"] >= 1

        for export_url in ["/api/jobs/export", "/api/export/excel"]:
            exp = client.get(export_url)
            assert exp.status_code == 200
            assert "spreadsheetml" in exp.headers.get("content-type", "")
    finally:
        with get_db_connection() as conn:
            conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
            conn.commit()


def test_payment_order_verification_and_license_alias():
    unique_email = f"pay_{int(time.time() * 1000)}@example.com"
    client.post("/api/auth/register", json={"name": "Pay Tester", "email": unique_email, "password": "Password123", "plan": "pro"})

    order_res = client.post("/api/payments/create-order", json={"plan_id": "pro"})
    assert order_res.status_code == 200
    order_id = order_res.json()["order_id"]

    # Reject invalid signature
    bad_verify = client.post(
        "/api/payments/verify",
        json={"razorpay_order_id": order_id, "razorpay_payment_id": "pay_bad", "razorpay_signature": "invalid_sig", "plan": "pro"},
    )
    assert bad_verify.status_code == 400

    # Verify with valid mock signature format when in test mode
    if order_res.json().get("is_mock"):
        pay_id = f"pay_test_{int(time.time())}"
        good_verify = client.post(
            "/api/payments/verify",
            json={
                "razorpay_order_id": order_id,
                "razorpay_payment_id": pay_id,
                "razorpay_signature": f"mock_sig_{order_id}_{pay_id}",
                "plan": "pro",
            },
        )
        assert good_verify.status_code == 200
        assert good_verify.json()["success"] is True
        assert good_verify.json()["subscription"]["isPro"] is True

    # Invalid license key check on both endpoints
    for lic_url in ["/api/payment/license/activate", "/api/subscription/activate-license"]:
        lic_res = client.post(lic_url, json={"license_key": "INVALID-KEY-0000"})
        assert lic_res.status_code == 400

    client.post("/api/auth/logout")
