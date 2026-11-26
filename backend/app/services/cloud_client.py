"""
Cloud API Client for the Local Desktop App.
When CLOUD_API_URL is set, forwards auth, subscription, payment, and quota checks
to the remote Cloud Auth & Billing API instead of trusting local SQLite.
"""
import os
from typing import Any, Dict, Optional

import httpx
from fastapi import HTTPException, Request

from ..core.config import CLOUD_API_URL
from ..core.logging import setup_logger

logger = setup_logger("cloud_client")


def get_cloud_api_url() -> str:
    return os.getenv("CLOUD_API_URL", CLOUD_API_URL).strip().rstrip("/")


def is_cloud_mode() -> bool:
    return bool(get_cloud_api_url())


def _extract_token(request: Request) -> Optional[str]:
    token = request.cookies.get("session_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1].strip()
    return token


def cloud_request(
    method: str,
    path: str,
    request: Optional[Request] = None,
    json_body: Optional[Dict[str, Any]] = None,
    timeout: float = 15.0,
) -> Dict[str, Any]:
    """Forward a synchronous request to CLOUD_API_URL with the caller's session token."""
    base = get_cloud_api_url()
    url = f"{base}{path}"
    headers: Dict[str, str] = {}
    cookies: Dict[str, str] = {}

    if request is not None:
        token = _extract_token(request)
        if token:
            headers["Authorization"] = f"Bearer {token}"
            cookies["session_token"] = token

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.request(method=method, url=url, json=json_body, headers=headers, cookies=cookies)
    except httpx.RequestError as e:
        logger.error(f"Cloud API unreachable ({url}): {e}")
        raise HTTPException(status_code=503, detail="Cloud authentication service is unreachable.")

    try:
        data = resp.json()
    except Exception:
        data = {"detail": resp.text}

    if resp.status_code >= 400:
        detail = data.get("detail") or data.get("message") or f"Cloud API error ({resp.status_code})"
        raise HTTPException(status_code=resp.status_code, detail=detail)

    return data
