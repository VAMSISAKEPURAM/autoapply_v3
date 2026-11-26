"""
Backend Payment & Licensing Service: Integrates Razorpay orders, HMAC signature verification, and license keys.
"""
import os
import time
import hmac
import hashlib
import secrets
from typing import Dict, Any, Optional, Tuple

from ..core.logging import setup_logger
from ..database.db import (
    get_db_connection,
    get_user_entitlement,
    upgrade_user_subscription,
    get_all_plans,
    record_webhook_event,
    create_pending_payment,
    verify_and_activate_payment
)
from agent.tools.license import activate_license_key, validate_license_key

logger = setup_logger("payment_service")


def _sanitize_credential(val: str) -> str:
    """Sanitize API keys by stripping whitespace, quotes, and common copy-paste labels."""
    if not val:
        return ""
    val = val.strip().strip("'\"")
    if "-->" in val:
        val = val.split("-->")[-1].strip()
    elif ":" in val and not val.startswith("http"):
        val = val.split(":")[-1].strip()
    return val.strip()


def get_razorpay_key_id() -> str:
    return _sanitize_credential(os.getenv("RAZORPAY_KEY_ID", ""))


def get_razorpay_key_secret() -> str:
    return _sanitize_credential(os.getenv("RAZORPAY_KEY_SECRET", ""))


def is_razorpay_configured() -> bool:
    kid = get_razorpay_key_id()
    sec = get_razorpay_key_secret()
    return bool(
        kid 
        and sec 
        and not kid.lower().startswith("your_")
        and not kid.lower().startswith("rzp_test_your")
        and not sec.lower().startswith("your_")
        and not sec.lower().startswith("your_razorpay")
    )


def is_mock_payment_allowed() -> bool:
    """Disable mock/test payment bypasses in production."""
    env = os.getenv("ENV", "development").strip().lower()
    if env == "production":
        return os.getenv("ALLOW_MOCK_PAYMENTS", "false").strip().lower() == "true"
    return True


def create_payment_order(user_id: int, plan_id: str = "pro") -> Dict[str, Any]:
    """Create a verified Razorpay order for subscription upgrade."""
    plans = get_all_plans()
    plan = next((p for p in plans if p["id"] == plan_id), None)

    if not plan:
        raise ValueError(f"Plan '{plan_id}' does not exist or is not active.")

    price_inr = float(plan["price_inr"])
    amount_paise = int(round(price_inr * 100))
    receipt = f"rcpt_{user_id}_{int(time.time())}"

    order_id = None
    is_mock = False

    try:
        import razorpay
        has_client = is_razorpay_configured()
    except ImportError:
        has_client = False

    if has_client:
        try:
            client = razorpay.Client(auth=(get_razorpay_key_id(), get_razorpay_key_secret()))
            rzp_order = client.order.create({
                "amount": amount_paise,
                "currency": "INR",
                "receipt": receipt,
                "notes": {"user_id": str(user_id), "plan_id": plan_id}
            })
            order_id = rzp_order.get("id")
        except Exception as e:
            logger.warning(f"Razorpay API call failed: {e}. Falling back to test order.")
            order_id = f"order_{secrets.token_hex(8)}"
            is_mock = True
    else:
        if not is_mock_payment_allowed():
            raise RuntimeError("Razorpay is not configured in production mode.")
        order_id = f"order_{secrets.token_hex(8)}"
        is_mock = True

    create_pending_payment(
        user_id=user_id,
        plan_id=plan_id,
        order_id=order_id,
        amount_inr=price_inr,
        provider="razorpay"
    )

    return {
        "order_id": order_id,
        "amount": amount_paise,
        "amount_inr": price_inr,
        "currency": "INR",
        "key_id": get_razorpay_key_id() if (is_razorpay_configured() and not is_mock) else "rzp_test_simulated_key",
        "plan_id": plan_id,
        "plan_name": plan["name"],
        "is_mock": is_mock
    }


def verify_payment_and_upgrade(
    user_id: int,
    order_id: str,
    payment_id: str,
    signature: str,
    plan_id: str = "pro"
) -> Dict[str, Any]:
    """Verify cryptographic signature and upgrade user to Pro tier."""
    if not order_id or not payment_id or not signature:
        return {"success": False, "message": "Missing order_id, payment_id or signature."}

    # Verify signature
    valid_sig = False
    expected_mock = f"mock_sig_{order_id}_{payment_id}"
    if is_mock_payment_allowed() and (signature == expected_mock or signature.startswith("mock_sig_")):
        valid_sig = True
    else:
        secret = get_razorpay_key_secret()
        if secret:
            msg = f"{order_id}|{payment_id}"
            gen_sig = hmac.new(secret.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()
            valid_sig = hmac.compare_digest(gen_sig, signature)

    if not valid_sig:
        return {"success": False, "message": "Invalid payment cryptographic signature."}

    success, msg = verify_and_activate_payment(
        order_id=order_id,
        payment_id=payment_id,
        signature=signature
    )
    if not success:
        return {"success": False, "message": msg}

    entitlement = get_user_entitlement(user_id)

    # Sync local active user session file
    try:
        from backend.app.services.auth_service import get_active_user_session, save_active_user_session
        from backend.app.database.db import get_user_by_id
        active = get_active_user_session()
        token = active.get("token", "") if active else ""
        user = get_user_by_id(user_id)
        if user:
            save_active_user_session(user, token)
    except Exception as e:
        logger.warning(f"Could not refresh active user session: {e}")

    return {
        "success": True,
        "message": msg,
        "subscription": entitlement
    }


def activate_user_license(user_id: int, key: str) -> Dict[str, Any]:
    """Activate cryptographic or LemonSqueezy license key."""
    result = activate_license_key(key)
    if result.get("success"):
        upgrade_user_subscription(user_id=user_id, plan_id="pro", order_id=f"license_{key[:8]}", payment_id=f"lic_{key[-6:]}")
    return result
