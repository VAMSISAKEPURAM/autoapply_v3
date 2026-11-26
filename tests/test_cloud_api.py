"""
End-to-End Test Suite for Standalone Cloud Auth, Billing & Quota API (cloud_api/main.py)
and Argon2id + Production Payment Guard against live Neon Postgres.
"""
import hashlib
import hmac
import json
import os
import time
from unittest.mock import patch

from fastapi.testclient import TestClient

from cloud_api.main import app as cloud_app
from backend.app.core.security import hash_password, verify_password

cloud_client = TestClient(cloud_app)


def test_cloud_health_and_argon2id_hashing():
    h = cloud_client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    pw_hash = hash_password("SuperSecret123")
    assert pw_hash.startswith("$argon2")
    assert verify_password("SuperSecret123", pw_hash) is True
    assert verify_password("WrongPass", pw_hash) is False


def test_cloud_auth_and_quota_enforcement():
    email = f"cloud_{int(time.time() * 1000)}@example.com"
    reg = cloud_client.post(
        "/api/auth/register",
        json={"name": "Cloud User", "email": email, "password": "CloudPassword123", "plan": "free"},
    )
    assert reg.status_code == 200
    assert reg.json()["success"] is True

    me = cloud_client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["authenticated"] is True
    assert me.json()["entitlement"]["dailyLimit"] == 10

    chk = cloud_client.post("/api/quota/check")
    assert chk.status_code == 200
    assert chk.json()["allowed"] is True

    con = cloud_client.post("/api/quota/consume", json={"platform": "naukri", "status": "applied"})
    assert con.status_code == 200
    assert con.json()["entitlement"]["usedToday"] == 1
    assert con.json()["entitlement"]["remainingToday"] == 9

    cloud_client.post("/api/auth/logout")


def test_production_payment_guard_blocks_mock_bypass():
    email = f"prodpay_{int(time.time() * 1000)}@example.com"
    cloud_client.post(
        "/api/auth/register",
        json={"name": "Prod Pay User", "email": email, "password": "CloudPassword123", "plan": "pro"},
    )

    with patch.dict(os.environ, {"ENV": "production", "ALLOW_MOCK_PAYMENTS": "false"}):
        bad_verify = cloud_client.post(
            "/api/payments/verify",
            json={
                "razorpay_order_id": "order_fake_123",
                "razorpay_payment_id": "pay_fake_123",
                "razorpay_signature": "mock_sig_order_fake_123_pay_fake_123",
                "plan": "pro",
            },
        )
        assert bad_verify.status_code == 400

    cloud_client.post("/api/auth/logout")


def test_razorpay_webhook_signature_and_idempotency():
    secret = "test_webhook_secret_123"
    payload = {
        "event": "payment.captured",
        "created_at": int(time.time()),
        "payload": {"payment": {"entity": {"id": "pay_wh_1", "order_id": "order_wh_missing"}}},
    }
    raw = json.dumps(payload).encode("utf-8")
    valid_sig = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()

    with patch.dict(os.environ, {"RAZORPAY_WEBHOOK_SECRET": secret}):
        bad = cloud_client.post("/api/webhooks/razorpay", content=raw, headers={"X-Razorpay-Signature": "wrong"})
        assert bad.status_code == 400

        evt_id = f"evt_{int(time.time() * 1000)}"
        ok = cloud_client.post(
            "/api/webhooks/razorpay",
            content=raw,
            headers={"X-Razorpay-Signature": valid_sig, "X-Razorpay-Event-Id": evt_id},
        )
        assert ok.status_code == 200
        assert ok.json()["status"] == "processed"

        dup = cloud_client.post(
            "/api/webhooks/razorpay",
            content=raw,
            headers={"X-Razorpay-Signature": valid_sig, "X-Razorpay-Event-Id": evt_id},
        )
        assert dup.status_code == 200
        assert dup.json()["status"] == "duplicate_ignored"
