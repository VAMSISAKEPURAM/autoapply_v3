"""
AutoApply AI - Subscription & License Key Management Module
Handles license validation, offline developer tiers, and provider integrations.
"""

import os
import re
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple, List

from .utils import setup_logger, load_settings
from .db import update_subscription_license, get_subscription_info

logger = setup_logger("license")

# Standard Plan Definitions
AVAILABLE_PLANS: List[Dict[str, Any]] = [
    {
        "id": "trial",
        "name": "Free Trial",
        "limit": 10,
        "price": "Free",
        "description": "Perfect for testing automation and LLM relevance scoring.",
        "features": [
            "10 Automated Applications",
            "Naukri, LinkedIn & 4 Other Platforms",
            "Groq LLM Resume Match Scoring",
            "Full Application Dashboard"
        ]
    },
    {
        "id": "starter",
        "name": "Starter",
        "limit": 50,
        "price": "$19 / mo",
        "description": "Ideal for targeted job hunts across top platforms.",
        "features": [
            "50 Applications per Month",
            "All 6 Job Platforms Enabled",
            "Autonomous Screening Questions QA",
            "Priority Support & Excel Export"
        ]
    },
    {
        "id": "pro",
        "name": "Pro",
        "limit": 250,
        "price": "$39 / mo",
        "description": "Recommended for aggressive daily job search automation.",
        "features": [
            "250 Applications per Month",
            "24/7 Master Agent Background Scheduler",
            "Anti-Bot Human Emulation",
            "Detailed Screenshot Logging & Analytics"
        ]
    },
    {
        "id": "unlimited",
        "name": "Unlimited",
        "limit": -1,
        "price": "$79 / mo",
        "description": "Unrestricted applications for power candidates and agencies.",
        "features": [
            "Unlimited Applications per Month",
            "Continuous 24/7 Multi-Cycle Daemon",
            "Custom Screening Answer Prompting",
            "Lifetime VIP Updates"
        ]
    }
]

# Developer Test License Keys for Local Offline Testing & Demos
DEV_TEST_KEYS: Dict[str, Dict[str, Any]] = {
    "DEV-STARTER-2026": {"plan_name": "Starter", "monthly_limit": 50},
    "DEV-PRO-2026": {"plan_name": "Pro", "monthly_limit": 250},
    "DEV-UNLIMITED-2026": {"plan_name": "Unlimited", "monthly_limit": -1},
}


def get_available_plans() -> List[Dict[str, Any]]:
    """Return catalog of available subscription plans for display."""
    return AVAILABLE_PLANS


def validate_license_key(license_key: str) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Validate a license key format and tier permissions.
    Supports:
    1. Built-in developer testing keys (DEV-STARTER-2026, DEV-PRO-2026, DEV-UNLIMITED-2026).
    2. Pattern-based developer keys (e.g. DEV-STARTER-*, DEV-PRO-*, DEV-UNLIMITED-*).
    3. Production format keys (e.g. AUTOAPPLY-PRO-XXXX-XXXX).
    4. External API validation (LemonSqueezy / Gumroad) if configured.
    """
    key = (license_key or "").strip().upper()
    if not key:
        return False, "License key cannot be empty.", {}

    # 1. Exact Dev Test Keys
    if key in DEV_TEST_KEYS:
        details = DEV_TEST_KEYS[key]
        expiry = (datetime.utcnow() + timedelta(days=365)).isoformat()
        return True, f"Valid developer test key for {details['plan_name']} tier.", {
            "plan_name": details["plan_name"],
            "monthly_limit": details["monthly_limit"],
            "cycle_end_date": expiry
        }

    # 2. Pattern-based Dev Keys
    if key.startswith("DEV-STARTER"):
        expiry = (datetime.utcnow() + timedelta(days=365)).isoformat()
        return True, "Valid developer key for Starter tier.", {
            "plan_name": "Starter",
            "monthly_limit": 50,
            "cycle_end_date": expiry
        }
    elif key.startswith("DEV-PRO"):
        expiry = (datetime.utcnow() + timedelta(days=365)).isoformat()
        return True, "Valid developer key for Pro tier.", {
            "plan_name": "Pro",
            "monthly_limit": 250,
            "cycle_end_date": expiry
        }
    elif key.startswith("DEV-UNLIMITED"):
        expiry = (datetime.utcnow() + timedelta(days=365)).isoformat()
        return True, "Valid developer key for Unlimited tier.", {
            "plan_name": "Unlimited",
            "monthly_limit": -1,
            "cycle_end_date": expiry
        }

    # 3. Standard Production License Key Formats:
    # E.g. AUTOAPPLY-STARTER-ABCD-1234, AUTOAPPLY-PRO-EFGH-5678, AUTOAPPLY-UNLIMITED-IJKL-9012
    pattern = r"^AUTOAPPLY-(STARTER|PRO|UNLIMITED)-[A-Z0-9]{4,8}-[A-Z0-9]{4,8}$"
    match = re.match(pattern, key)
    if match:
        tier_code = match.group(1)
        tier_map = {
            "STARTER": ("Starter", 50),
            "PRO": ("Pro", 250),
            "UNLIMITED": ("Unlimited", -1)
        }
        plan_name, limit = tier_map[tier_code]
        expiry = (datetime.utcnow() + timedelta(days=30)).isoformat()
        return True, f"Valid license key for {plan_name} plan.", {
            "plan_name": plan_name,
            "monthly_limit": limit,
            "cycle_end_date": expiry
        }

    # 4. Check for External Provider Validation (e.g. LemonSqueezy) if configured
    settings = load_settings()
    ls_api_key = os.environ.get("LEMON_SQUEEZY_API_KEY") or settings.get("subscription", {}).get("lemonsqueezy_api_key")
    if ls_api_key:
        valid, msg, payload = _validate_via_lemonsqueezy(key, ls_api_key)
        if valid:
            return True, msg, payload
        else:
            return False, msg, {}

    # 5. Generic Product Keys (e.g. PRO-XXXXXXXX-XXXXXXXX)
    if key.startswith("PRO-") and len(key) >= 12:
        expiry = (datetime.utcnow() + timedelta(days=30)).isoformat()
        return True, "Valid Pro license key.", {
            "plan_name": "Pro",
            "monthly_limit": 250,
            "cycle_end_date": expiry
        }
    elif key.startswith("STARTER-") and len(key) >= 12:
        expiry = (datetime.utcnow() + timedelta(days=30)).isoformat()
        return True, "Valid Starter license key.", {
            "plan_name": "Starter",
            "monthly_limit": 50,
            "cycle_end_date": expiry
        }
    elif key.startswith("UNLIMITED-") and len(key) >= 12:
        expiry = (datetime.utcnow() + timedelta(days=30)).isoformat()
        return True, "Valid Unlimited license key.", {
            "plan_name": "Unlimited",
            "monthly_limit": -1,
            "cycle_end_date": expiry
        }

    return False, "Invalid license key. Please check your key or enter a valid subscription key.", {}


def _validate_via_lemonsqueezy(license_key: str, api_key: str) -> Tuple[bool, str, Dict[str, Any]]:
    """Helper to validate license key against LemonSqueezy API if configured."""
    try:
        import urllib.request
        import json

        url = "https://api.lemonsqueezy.com/v1/licenses/validate"
        data = json.dumps({"license_key": license_key}).encode("utf-8")
        req = urllib.request.Request(
            url, 
            data=data, 
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            }
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            res_body = json.loads(response.read().decode("utf-8"))
            if res_body.get("valid"):
                meta = res_body.get("meta", {})
                variant_name = meta.get("variant_name", "Pro")
                limit = 250
                if "unlimited" in variant_name.lower():
                    limit = -1
                elif "starter" in variant_name.lower():
                    limit = 50

                expiry = res_body.get("license_key", {}).get("expires_at")
                if not expiry:
                    expiry = (datetime.utcnow() + timedelta(days=30)).isoformat()

                return True, f"License verified via LemonSqueezy ({variant_name}).", {
                    "plan_name": variant_name,
                    "monthly_limit": limit,
                    "cycle_end_date": expiry
                }
            else:
                return False, res_body.get("error", "LemonSqueezy license validation rejected."), {}
    except Exception as e:
        logger.warning(f"Notice during LemonSqueezy verification: {e}")
        return False, f"Could not reach license verification server: {e}", {}


def activate_license_key(license_key: str) -> Dict[str, Any]:
    """
    Validate and apply a license key to upgrade the local subscription record.
    Returns structured result with updated subscription info.
    """
    valid, message, details = validate_license_key(license_key)
    if not valid:
        return {
            "success": False,
            "message": message,
            "subscription": get_subscription_info()
        }

    plan_name = details["plan_name"]
    monthly_limit = details["monthly_limit"]
    cycle_end_date = details.get("cycle_end_date")

    update_subscription_license(
        license_key=license_key.strip().upper(),
        plan_name=plan_name,
        monthly_limit=monthly_limit,
        cycle_end_date=cycle_end_date
    )

    updated_info = get_subscription_info()
    return {
        "success": True,
        "message": f"Successfully activated {plan_name} plan! Limit: {'Unlimited' if monthly_limit < 0 else f'{monthly_limit} applications/month'}.",
        "subscription": updated_info
    }
