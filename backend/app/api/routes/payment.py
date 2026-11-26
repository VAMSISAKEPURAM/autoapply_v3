"""
Backend Payment & Subscription Routes: Plans catalog, Razorpay checkout, and license validation.
"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Dict, Any, Optional

from backend.app.services.payment_service import (
    create_payment_order,
    verify_payment_and_upgrade,
    activate_user_license
)
from backend.app.api.dependencies.auth_dep import get_current_user_or_dev, require_authenticated_user
from backend.app.database.db import (
    get_all_plans,
    get_user_entitlement,
    get_active_quota_warning,
    dismiss_quota_warning
)

router = APIRouter(tags=["Payment & Entitlements"])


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


from backend.app.services.cloud_client import is_cloud_mode, cloud_request


@router.get("/api/plans")
async def get_plans_endpoint():
    """Retrieve catalog of subscription tiers."""
    if is_cloud_mode():
        return cloud_request("GET", "/api/plans")
    return {"plans": get_all_plans()}


@router.get("/api/subscription/status")
@router.get("/api/subscriptions/status")
async def get_subscription_status_endpoint(request: Request):
    """Retrieve current subscription entitlement and available plans for the active user."""
    if is_cloud_mode():
        return cloud_request("GET", "/api/subscription/status", request=request)
    user = get_current_user_or_dev(request)
    entitlement = get_user_entitlement(user["id"])
    return {
        "subscription": entitlement,
        "availablePlans": get_all_plans()
    }


@router.post("/api/payment/create-order")
@router.post("/api/payments/create-order")
async def create_order_endpoint(payload: OrderPayload, request: Request):
    """Generate real Razorpay order for UPI/Card checkout."""
    if is_cloud_mode():
        return cloud_request("POST", "/api/payments/create-order", request=request, json_body=payload.model_dump())
    user = require_authenticated_user(request)
    try:
        plan_name = payload.get_plan()
        order_data = create_payment_order(user_id=user["id"], plan_id=plan_name)
        return {
            "success": True,
            "order": order_data,
            **order_data
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/api/payment/verify")
@router.post("/api/payments/verify")
async def verify_payment_endpoint(payload: VerifyPayload, request: Request):
    """Verify Razorpay payment signature and activate Pro tier."""
    if is_cloud_mode():
        return cloud_request("POST", "/api/payments/verify", request=request, json_body=payload.model_dump())
    user = require_authenticated_user(request)
    result = verify_payment_and_upgrade(
        user_id=user["id"],
        order_id=payload.razorpay_order_id,
        payment_id=payload.razorpay_payment_id,
        signature=payload.razorpay_signature,
        plan_id=payload.plan or "pro"
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "Verification failed."))
    return result


@router.post("/api/payment/license/activate")
@router.post("/api/subscription/activate-license")
async def activate_license_endpoint(payload: LicensePayload, request: Request):
    """Activate subscription using offline or LemonSqueezy license key."""
    if is_cloud_mode():
        return cloud_request("POST", "/api/subscription/activate-license", request=request, json_body=payload.model_dump())
    user = require_authenticated_user(request)
    result = activate_user_license(user_id=user["id"], key=payload.license_key)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error") or result.get("message", "Invalid license key."))
    return result


@router.get("/api/quota/alert")
async def get_quota_alert_endpoint(request: Request):
    """Get active quota warning alert for current user."""
    user = get_current_user_or_dev(request)
    alert = get_active_quota_warning(user["id"])
    return {"alert": alert}


@router.post("/api/quota/alert/dismiss")
async def dismiss_quota_alert_endpoint(request: Request):
    """Dismiss active quota warning alert."""
    user = get_current_user_or_dev(request)
    dismiss_quota_warning(user["id"])
    return {"success": True}

