"""
Unit and Integration Tests for Authentication, Password Security, and Protected Route Enforcement.
"""
import json
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.security import hash_password, verify_password, create_session_token, verify_session_token
from backend.app.database.db import get_user_by_email, get_db_connection
from backend.app.services.auth_service import ACTIVE_USER_FILE


@pytest.fixture
def client():
    return TestClient(app)


def test_pbkdf2_password_hashing():
    """Verify strong password hashing (Argon2id or PBKDF2-SHA256 100k iterations) with unique per-hash salts."""
    raw_pass = "SecureSecretPassword123!"
    h1 = hash_password(raw_pass)
    h2 = hash_password(raw_pass)

    assert h1 != h2
    if h1.startswith("$argon2"):
        assert h1.startswith("$argon2id$")
    else:
        parts1 = h1.split("$")
        assert len(parts1) == 3
        assert parts1[0] == "pbkdf2:sha256:100000"
        assert len(parts1[1]) == 32
        parts2 = h2.split("$")
        assert parts1[1] != parts2[1]
        assert parts1[2] != parts2[2]

    # Verification must succeed for correct password and fail for wrong password
    assert verify_password(raw_pass, h1) is True
    assert verify_password(raw_pass, h2) is True
    assert verify_password("WrongPassword!", h1) is False
    assert verify_password("", h1) is False


def test_session_token_cryptography():
    """Verify HMAC-SHA256 session token generation and tamper detection."""
    token = create_session_token(user_id=42, email="testuser@example.com", role="user")
    assert "." in token

    valid, data = verify_session_token(token)
    assert valid is True
    assert data["uid"] == 42
    assert data["email"] == "testuser@example.com"

    # Tampered token must be rejected
    tampered = token[:-4] + "abcd"
    valid_bad, _ = verify_session_token(tampered)
    assert valid_bad is False


def test_auth_registration_and_login_flow(client):
    """Test user registration, duplicate email handling, login, and session persistence."""
    test_email = f"pytest_user_{int(pytest.importorskip('time').time())}@example.com"
    test_pass = "P@ssword123!"
    test_name = "PyTest Candidate"

    # 1. Register new user
    res_reg = client.post("/api/auth/register", json={
        "name": test_name,
        "email": test_email,
        "password": test_pass,
        "plan": "free"
    })
    assert res_reg.status_code == 200, res_reg.text
    data_reg = res_reg.json()
    assert data_reg["success"] is True
    assert data_reg["user"]["email"] == test_email
    token = data_reg["token"]
    assert token

    # Active user session file should exist
    assert ACTIVE_USER_FILE.exists()
    with open(ACTIVE_USER_FILE, "r", encoding="utf-8") as f:
        sess = json.load(f)
        assert sess["email"] == test_email

    # 2. Duplicate registration with same email must fail with 400
    res_dup = client.post("/api/auth/register", json={
        "name": test_name,
        "email": test_email,
        "password": test_pass
    })
    assert res_dup.status_code == 400
    assert "already exists" in res_dup.json()["detail"].lower()

    # 3. Login with wrong password must fail with 401
    res_wrong = client.post("/api/auth/login", json={
        "email": test_email,
        "password": "IncorrectPassword!"
    })
    assert res_wrong.status_code == 401

    # 4. Login with correct credentials must succeed
    res_login = client.post("/api/auth/login", json={
        "email": test_email,
        "password": test_pass
    })
    assert res_login.status_code == 200
    assert res_login.json()["success"] is True

    # 5. Logout must delete active session file and clear cookies
    res_logout = client.post("/api/auth/logout")
    assert res_logout.status_code == 200
    assert not ACTIVE_USER_FILE.exists()


def test_unauthenticated_requests_to_protected_routes_rejected(client):
    """Verify that sensitive routes return 401 Unauthorized when unauthenticated."""
    # Ensure active_user.json is cleared
    if ACTIVE_USER_FILE.exists():
        ACTIVE_USER_FILE.unlink()

    # Protected routes must reject unauthenticated requests
    protected_endpoints = [
        ("GET", "/api/config", None),
        ("GET", "/api/resume", None),
        ("GET", "/api/jobs", None),
        ("GET", "/api/stats", None),
        ("GET", "/api/platforms", None),
        ("GET", "/api/status", None),
        ("GET", "/api/agent/logs", None),
        ("POST", "/api/agent/run", {"action": "run"}),
        ("POST", "/api/agent/stop", {}),
        ("POST", "/api/config", {"candidate": {}}),
        ("POST", "/api/resume", {"content": "Sample"}),
        ("POST", "/api/platforms/login/naukri", {}),
        ("POST", "/api/platforms/reset", {"platform": "naukri"}),
        ("POST", "/api/payment/create-order", {"plan": "pro"}),
        ("POST", "/api/scheduler/start", {}),
        ("POST", "/api/scheduler/stop", {}),
    ]

    # Create unauthenticated client (no cookie, no auth header)
    unauth_client = TestClient(app, cookies={})
    for method, path, json_body in protected_endpoints:
        if method == "POST":
            res = unauth_client.post(path, json=json_body)
        else:
            res = unauth_client.get(path)
        assert res.status_code == 401, f"Expected 401 for {method} {path}, got {res.status_code}: {res.text}"

    # Verify security headers are present on health endpoint
    health_res = unauth_client.get("/health")
    assert health_res.status_code == 200
    assert health_res.headers.get("X-Content-Type-Options") == "nosniff"
    assert health_res.headers.get("X-Frame-Options") == "DENY"
