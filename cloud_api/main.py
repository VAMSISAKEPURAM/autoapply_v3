"""
AutoApply AI — Standalone Cloud Auth, Subscription, Razorpay & Quota API.
Deployable to Render / Fly.io / Railway backed by Neon Lakebase Postgres.
Keeps DATABASE_URL, SAAS_SECRET_KEY, and RAZORPAY_KEY_SECRET strictly on the server.
"""
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.core.config import HOST  # loads .env
from backend.app.core.logging import setup_logger
from backend.app.core.security import create_session_token, verify_session_token
from backend.app.database.db import (
    init_db,
    register_user,
    authenticate_user,
    get_user_by_id,
    get_all_plans,
    get_user_entitlement,
    record_user_usage,
    record_webhook_event,
    verify_and_activate_payment,
)
from backend.app.services.payment_service import (
    create_payment_order,
    verify_payment_and_upgrade,
    activate_user_license,
)

logger = setup_logger("cloud_api")

ENV = os.getenv("ENV", "development").lower()
IS_PROD = ENV == "production"
CLOUD_PORT = int(os.getenv("PORT", os.getenv("CLOUD_PORT", "8001")))
RAW_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:5173,http://localhost:5173")
ALLOWED_ORIGINS = [o.strip() for o in RAW_ORIGINS.split(",") if o.strip()]

app = FastAPI(
    title="AutoApply AI — Cloud Auth & Billing API",
    description="Multi-tenant cloud authentication, Razorpay billing, and daily quota enforcement.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RegisterPayload(BaseModel):
    name: str
    email: str
    password: str
    plan: Optional[str] = "free"


class LoginPayload(BaseModel):
    email: str
    password: str


class OrderPayload(BaseModel):
    plan: Optional[str] = "pro"
    plan_id: Optional[str] = None

    def get_plan(self) -> str:
        return self.plan_id or self.plan or "pro"


class VerifyPayload(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
    plan: Optional[str] = "pro"


class LicensePayload(BaseModel):
    license_key: str


class QuotaConsumePayload(BaseModel):
    platform: str = "naukri"
    job_id: Optional[int] = None
    status: str = "applied"


def _extract_cloud_user(request: Request) -> Optional[Dict[str, Any]]:
    token = request.cookies.get("session_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1].strip()
    if not token:
        return None
    valid, data = verify_session_token(token)
    if not valid or not data:
        return None
    return get_user_by_id(data["uid"])


def _require_cloud_user(request: Request) -> Dict[str, Any]:
    user = _extract_cloud_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return user


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=IS_PROD,
        max_age=14 * 86400,
        samesite="lax",
    )


@app.on_event("startup")
async def on_startup():
    init_db()
    logger.info("Cloud Auth & Billing API ready.")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "cloud-auth-billing-api", "env": ENV}


@app.post("/api/auth/register")
async def cloud_register(payload: RegisterPayload, response: Response):
    success, msg, user = register_user(
        name=payload.name,
        email=payload.email,
        password=payload.password,
        plan_id=payload.plan or "free",
    )
    if not success or not user:
        raise HTTPException(status_code=400, detail=msg)
    token = create_session_token(user["id"], user["email"], user.get("role", "user"))
    _set_auth_cookie(response, token)
    return {"success": True, "message": msg, "user": user, "token": token, "redirect": "/"}


@app.post("/api/auth/login")
async def cloud_login(payload: LoginPayload, response: Response):
    success, msg, user = authenticate_user(payload.email, payload.password)
    if not success or not user:
        raise HTTPException(status_code=401, detail=msg)
    token = create_session_token(user["id"], user["email"], user.get("role", "user"))
    _set_auth_cookie(response, token)
    return {"success": True, "message": msg, "user": user, "token": token, "redirect": "/"}


@app.get("/api/auth/me")
async def cloud_me(request: Request):
    user = _extract_cloud_user(request)
    if not user:
        return {"authenticated": False, "user": None, "entitlement": None}
    entitlement = get_user_entitlement(user["id"])
    return {
        "authenticated": True,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "displayName": user.get("display_name") or user.get("name"),
            "role": user.get("role", "user"),
            "signupPlan": user.get("signup_plan", "free"),
            "entitlement": entitlement,
        },
        "entitlement": entitlement,
        "isLocalDev": False,
    }


@app.post("/api/auth/logout")
async def cloud_logout(response: Response):
    response.delete_cookie("session_token")
    return {"success": True, "message": "Successfully logged out."}


@app.get("/api/plans")
async def cloud_plans():
    return {"plans": get_all_plans()}


@app.get("/api/subscription/status")
@app.get("/api/subscriptions/status")
async def cloud_subscription_status(request: Request):
    user = _require_cloud_user(request)
    return {
        "subscription": get_user_entitlement(user["id"]),
        "availablePlans": get_all_plans(),
    }


@app.post("/api/payments/create-order")
@app.post("/api/payment/create-order")
async def cloud_create_order(payload: OrderPayload, request: Request):
    user = _require_cloud_user(request)
    try:
        order_data = create_payment_order(user_id=user["id"], plan_id=payload.get_plan())
        return {"success": True, "order": order_data, **order_data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/payments/verify")
@app.post("/api/payment/verify")
async def cloud_verify_payment(payload: VerifyPayload, request: Request):
    user = _require_cloud_user(request)
    result = verify_payment_and_upgrade(
        user_id=user["id"],
        order_id=payload.razorpay_order_id,
        payment_id=payload.razorpay_payment_id,
        signature=payload.razorpay_signature,
        plan_id=payload.plan or "pro",
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "Verification failed."))
    return result


@app.post("/api/payment/license/activate")
@app.post("/api/subscription/activate-license")
async def cloud_activate_license(payload: LicensePayload, request: Request):
    user = _require_cloud_user(request)
    result = activate_user_license(user_id=user["id"], key=payload.license_key)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error") or result.get("message", "Invalid license key."))
    return result


@app.post("/api/webhooks/razorpay")
async def razorpay_webhook(request: Request):
    """Verify Razorpay webhook signature and idempotently activate Pro on payment.captured."""
    webhook_secret = os.getenv("RAZORPAY_WEBHOOK_SECRET", "").strip()
    if not webhook_secret:
        raise HTTPException(status_code=503, detail="Razorpay webhook secret not configured.")

    raw_body = await request.body()
    sig = request.headers.get("X-Razorpay-Signature", "")
    expected = hmac.new(webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    if not sig or not hmac.compare_digest(expected, sig):
        raise HTTPException(status_code=400, detail="Invalid Razorpay webhook signature.")

    event = json.loads(raw_body.decode("utf-8"))
    event_id = request.headers.get("X-Razorpay-Event-Id") or f"{event.get('event')}_{event.get('created_at')}"
    event_type = event.get("event", "unknown")

    is_new = record_webhook_event(event_id, event_type, raw_body.decode("utf-8"))
    if not is_new:
        return {"status": "duplicate_ignored"}

    if event_type in ("payment.captured", "order.paid"):
        entity = event.get("payload", {}).get("payment", {}).get("entity", {})
        order_id = entity.get("order_id")
        payment_id = entity.get("id")
        if order_id and payment_id:
            verify_and_activate_payment(order_id=order_id, payment_id=payment_id, signature=sig, raw_payload=raw_body.decode("utf-8"))

    return {"status": "processed"}


@app.post("/api/quota/check")
async def cloud_quota_check(request: Request):
    """Check whether authenticated user has remaining daily quota."""
    user = _require_cloud_user(request)
    entitlement = get_user_entitlement(user["id"])
    return {
        "allowed": not entitlement.get("isQuotaExceeded", False),
        "entitlement": entitlement,
    }


@app.post("/api/quota/consume")
async def cloud_quota_consume(payload: QuotaConsumePayload, request: Request):
    """Enforce daily limit server-side and atomically record an application attempt."""
    user = _require_cloud_user(request)
    entitlement = get_user_entitlement(user["id"])
    if entitlement.get("isQuotaExceeded"):
        raise HTTPException(
            status_code=429,
            detail="Daily Free tier quota (10 applications/day) exceeded. Upgrade to Pro for unlimited applications.",
        )
    rec_id = record_user_usage(
        user_id=user["id"],
        job_id=payload.job_id,
        platform=payload.platform,
        status=payload.status,
    )
    updated = get_user_entitlement(user["id"])
    return {"allowed": True, "usageRecordId": rec_id, "entitlement": updated}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("cloud_api.main:app", host="0.0.0.0", port=CLOUD_PORT, reload=False)
