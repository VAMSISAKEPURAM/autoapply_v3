"""
Neon Lakebase Postgres adapter for Cloud SaaS tables:
users, plans, subscriptions, payments, usage_records, webhook_events, quota_alerts.

Follows Neon best practices:
- Runtime queries use pooled DATABASE_URL (-pooler endpoint).
- Schema initialization / migrations use direct DATABASE_URL_UNPOOLED.
"""
import json
import os
import socket
import time
import threading
import urllib.request
from urllib.parse import urlparse
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any, Tuple

import psycopg
from psycopg.rows import dict_row

from ..core.config import DATABASE_URL, DATABASE_URL_UNPOOLED
from ..core.logging import setup_logger
from ..core.security import hash_password, verify_password

logger = setup_logger("neon_pg")
IST = timezone(timedelta(hours=5, minutes=30))
_schema_initialized = False
_pooler_unavailable = False
_cache_lock = threading.Lock()
_USER_CACHE: Dict[int, Tuple[float, Dict[str, Any]]] = {}
_ENTITLEMENT_CACHE: Dict[int, Tuple[float, Dict[str, Any]]] = {}
_USER_CACHE_TTL = 60.0
_ENTITLEMENT_CACHE_TTL = 30.0
_HOST_IP_CACHE: Dict[str, Tuple[float, List[str]]] = {}
_WORKING_HOSTADDR: Dict[str, str] = {}
_HOST_IP_TTL = 300.0


def invalidate_pg_user_cache(user_id: Optional[int] = None) -> None:
    """Invalidate cached user/entitlement records after mutations."""
    with _cache_lock:
        if user_id is None:
            _USER_CACHE.clear()
            _ENTITLEMENT_CACHE.clear()
        else:
            _USER_CACHE.pop(user_id, None)
            _ENTITLEMENT_CACHE.pop(user_id, None)


def is_neon_enabled() -> bool:
    """Return True when a Postgres DATABASE_URL is configured."""
    url = os.getenv("DATABASE_URL", DATABASE_URL)
    return bool(url and url.startswith(("postgresql://", "postgres://")))


def _get_pooled_dsn() -> str:
    return os.getenv("DATABASE_URL", DATABASE_URL)


def _get_direct_dsn() -> str:
    return os.getenv("DATABASE_URL_UNPOOLED", DATABASE_URL_UNPOOLED) or _get_pooled_dsn()


def _get_today_ist() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d")


def _seconds_until_midnight_ist() -> int:
    now_ist = datetime.now(IST)
    tomorrow = (now_ist + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(0, int((tomorrow - now_ist).total_seconds()))


def _resolve_pg_host_ips(hostname: str) -> List[str]:
    """Resolve IPv4 addresses for a Postgres host using OS DNS, falling back to DoH."""
    if not hostname:
        return []
    now = time.time()
    with _cache_lock:
        cached = _HOST_IP_CACHE.get(hostname)
        if cached and (now - cached[0]) < _HOST_IP_TTL:
            return list(cached[1])

    ips: List[str] = []
    try:
        infos = socket.getaddrinfo(hostname, 5432, socket.AF_INET, socket.SOCK_STREAM)
        ips = list(dict.fromkeys(info[4][0] for info in infos if info and info[4]))
    except Exception:
        ips = []

    if not ips:
        doh_urls = [
            (f"https://dns.google/resolve?name={hostname}&type=A", {}),
            (f"https://cloudflare-dns.com/dns-query?name={hostname}&type=A", {"Accept": "application/dns-json"}),
        ]
        for url, headers in doh_urls:
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=4) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                ips = list(dict.fromkeys(
                    a["data"] for a in data.get("Answer", []) if a.get("type") == 1 and a.get("data")
                ))
                if ips:
                    logger.info(f"Resolved {hostname} via DoH fallback: {ips}")
                    break
            except Exception:
                continue

    if ips:
        with _cache_lock:
            _HOST_IP_CACHE[hostname] = (now, ips)
    return ips


def _connect_pg_dsn(dsn: str) -> psycopg.Connection:
    """Connect to Postgres using cached working IP first, then per-IP hostaddr fallback."""
    hostname = urlparse(dsn).hostname or ""
    with _cache_lock:
        preferred_ip = _WORKING_HOSTADDR.get(hostname)

    if preferred_ip:
        try:
            return psycopg.connect(dsn, row_factory=dict_row, hostaddr=preferred_ip, connect_timeout=4)
        except psycopg.OperationalError:
            with _cache_lock:
                _WORKING_HOSTADDR.pop(hostname, None)

    ips = _resolve_pg_host_ips(hostname)
    if ips:
        last_err: Optional[Exception] = None
        for ip in ips:
            try:
                conn = psycopg.connect(dsn, row_factory=dict_row, hostaddr=ip, connect_timeout=4)
                with _cache_lock:
                    _WORKING_HOSTADDR[hostname] = ip
                return conn
            except psycopg.OperationalError as err:
                last_err = err
        if last_err:
            raise last_err

    return psycopg.connect(dsn, row_factory=dict_row, connect_timeout=6)


@contextmanager
def get_pg_connection(direct: bool = False):
    """Open a psycopg3 connection with dict_row factory, skipping broken pooler DNS once detected."""
    global _pooler_unavailable
    use_direct = direct or _pooler_unavailable
    dsn = _get_direct_dsn() if use_direct else _get_pooled_dsn()
    try:
        conn = _connect_pg_dsn(dsn)
    except psycopg.OperationalError as err:
        fallback_dsn = _get_direct_dsn()
        if not use_direct and fallback_dsn and fallback_dsn != dsn:
            logger.warning(f"Pooled Neon connection failed ({err}); switching to direct endpoint.")
            _pooler_unavailable = True
            conn = _connect_pg_dsn(fallback_dsn)
        else:
            raise
    try:
        yield conn
    finally:
        conn.close()


def init_pg_schema() -> None:
    """Create Cloud SaaS tables and seed default Free/Pro plans in Neon Postgres."""
    global _schema_initialized
    if _schema_initialized or not is_neon_enabled():
        return

    with get_pg_connection(direct=True) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    google_id TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    display_name TEXT,
                    avatar_url TEXT,
                    password_hash TEXT,
                    signup_plan TEXT DEFAULT 'free',
                    role TEXT DEFAULT 'user',
                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                    last_login_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_pg_users_email ON users (email);
                CREATE INDEX IF NOT EXISTS idx_pg_users_google ON users (google_id);

                CREATE TABLE IF NOT EXISTS plans (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    price_inr DOUBLE PRECISION NOT NULL,
                    currency TEXT DEFAULT 'INR',
                    daily_limit INTEGER NOT NULL,
                    billing_type TEXT DEFAULT 'one_time_test',
                    is_active BOOLEAN DEFAULT TRUE,
                    features_json TEXT,
                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                );

                INSERT INTO plans (id, name, price_inr, currency, daily_limit, billing_type, is_active, features_json)
                VALUES
                    ('free', 'Free', 0, 'INR', 10, 'free', TRUE, '["10 applications per day", "Naukri, LinkedIn, Indeed, Shine, Foundit, Instahyre", "Groq LLM fit scoring", "Screening questions QA", "Automatic 00:00 IST daily reset"]'),
                    ('pro', 'Pro', 1.00, 'INR', -1, 'one_time_test', TRUE, '["Unlimited applications per day", "Priority 24/7 autonomous daemon", "All 6 job platforms", "Anti-bot human jitter", "Instant verified Pro badge", "Zero daily cap"]')
                ON CONFLICT (id) DO NOTHING;

                CREATE TABLE IF NOT EXISTS subscriptions (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    plan_id TEXT NOT NULL REFERENCES plans(id),
                    status TEXT NOT NULL DEFAULT 'active',
                    start_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                    end_date TIMESTAMPTZ,
                    source_payment_id INTEGER,
                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_pg_subs_user ON subscriptions (user_id);

                CREATE TABLE IF NOT EXISTS payments (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id),
                    plan_id TEXT NOT NULL REFERENCES plans(id),
                    provider TEXT DEFAULT 'razorpay',
                    order_id TEXT UNIQUE NOT NULL,
                    payment_id TEXT UNIQUE,
                    signature TEXT,
                    amount_inr DOUBLE PRECISION NOT NULL,
                    currency TEXT DEFAULT 'INR',
                    status TEXT NOT NULL DEFAULT 'CREATED',
                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                    verified_at TIMESTAMPTZ,
                    raw_payload TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_pg_payments_order ON payments (order_id);
                CREATE INDEX IF NOT EXISTS idx_pg_payments_user ON payments (user_id);

                CREATE TABLE IF NOT EXISTS usage_records (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id),
                    job_id INTEGER,
                    platform TEXT NOT NULL,
                    usage_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'applied',
                    attempted_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_pg_usage_user_date ON usage_records (user_id, usage_date);

                CREATE TABLE IF NOT EXISTS webhook_events (
                    id SERIAL PRIMARY KEY,
                    provider_event_id TEXT UNIQUE NOT NULL,
                    event_type TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'PROCESSED',
                    received_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS quota_alerts (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER DEFAULT 1,
                    alert_type TEXT DEFAULT 'free_limit_reached',
                    message TEXT NOT NULL,
                    is_active INTEGER DEFAULT 1,
                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS platform_sessions (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    platform TEXT NOT NULL,
                    storage_state_json TEXT NOT NULL,
                    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE (user_id, platform)
                );
                CREATE INDEX IF NOT EXISTS idx_pg_platform_sessions_user ON platform_sessions (user_id);
            """)
        conn.commit()
    _schema_initialized = True
    logger.info("Neon Lakebase Postgres schema initialized.")


def pg_register_user(name: str, email: str, password: str, plan_id: str = "free") -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    init_pg_schema()
    clean_email = email.strip().lower()
    clean_name = name.strip() or clean_email.split("@")[0]
    pw_hash = hash_password(password)
    signup_plan = "pro" if plan_id == "pro" else "free"

    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE email = %s", (clean_email,))
            if cur.fetchone():
                return False, "An account with this email already exists. Please sign in.", None

            cur.execute(
                """
                INSERT INTO users (google_id, email, display_name, password_hash, signup_plan, role)
                VALUES (%s, %s, %s, %s, %s, 'user')
                RETURNING *
                """,
                (f"email:{clean_email}", clean_email, clean_name, pw_hash, signup_plan),
            )
            user_row = cur.fetchone()
            user_id = user_row["id"]

            cur.execute(
                """
                INSERT INTO subscriptions (user_id, plan_id, status)
                VALUES (%s, 'free', 'active')
                """,
                (user_id,),
            )
        conn.commit()
    return True, "Account created successfully.", dict(user_row)


def pg_authenticate_user(email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    init_pg_schema()
    clean_email = email.strip().lower()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE email = %s", (clean_email,))
            user = cur.fetchone()
            if not user:
                return False, "No account found with this email.", None
            if not verify_password(password, user.get("password_hash") or ""):
                return False, "Incorrect password. Please try again.", None
            cur.execute("UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE id = %s", (user["id"],))
        conn.commit()
    return True, "Login successful.", dict(user)


def pg_get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    now = time.time()
    with _cache_lock:
        cached = _USER_CACHE.get(user_id)
        if cached and (now - cached[0]) < _USER_CACHE_TTL:
            return cached[1]
    init_pg_schema()
    try:
        with get_pg_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
                row = cur.fetchone()
                user_dict = dict(row) if row else None
                if user_dict:
                    with _cache_lock:
                        _USER_CACHE[user_id] = (time.time(), user_dict)
                return user_dict
    except Exception as e:
        with _cache_lock:
            stale = _USER_CACHE.get(user_id)
            if stale:
                logger.warning(f"Neon unreachable for user {user_id}, using cached profile: {e}")
                return stale[1]
        raise


def pg_get_or_create_user(google_id: str, email: str, display_name: str = "", avatar_url: str = "", default_plan: str = "free") -> Dict[str, Any]:
    init_pg_schema()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE google_id = %s OR email = %s", (google_id, email))
            row = cur.fetchone()
            if row:
                cur.execute("UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE id = %s", (row["id"],))
                conn.commit()
                return dict(row)
            cur.execute(
                """
                INSERT INTO users (google_id, email, display_name, avatar_url, signup_plan, role)
                VALUES (%s, %s, %s, %s, %s, 'user')
                RETURNING *
                """,
                (google_id, email, display_name or email.split("@")[0], avatar_url, default_plan),
            )
            new_row = cur.fetchone()
            cur.execute(
                "INSERT INTO subscriptions (user_id, plan_id, status) VALUES (%s, %s, 'active')",
                (new_row["id"], default_plan),
            )
        conn.commit()
        return dict(new_row)


def pg_get_all_plans() -> List[Dict[str, Any]]:
    init_pg_schema()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM plans WHERE is_active = TRUE ORDER BY price_inr ASC")
            rows = cur.fetchall()
            result = []
            for r in rows:
                d = dict(r)
                if d.get("features_json"):
                    try:
                        d["features"] = json.loads(d["features_json"])
                    except Exception:
                        d["features"] = []
                result.append(d)
            return result


def pg_get_user_entitlement(user_id: int) -> Dict[str, Any]:
    now = time.time()
    with _cache_lock:
        cached = _ENTITLEMENT_CACHE.get(user_id)
        if cached and (now - cached[0]) < _ENTITLEMENT_CACHE_TTL:
            return cached[1]
    init_pg_schema()
    today_ist = _get_today_ist()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT s.*, p.name as plan_name, p.price_inr, p.daily_limit, p.features_json
                FROM subscriptions s
                JOIN plans p ON s.plan_id = p.id
                WHERE s.user_id = %s AND s.status = 'active'
                ORDER BY s.id DESC LIMIT 1
                """,
                (user_id,),
            )
            sub_row = cur.fetchone()
            if not sub_row:
                plan_id, plan_name, daily_limit, is_pro = "free", "Free", 10, False
            else:
                plan_id = sub_row["plan_id"]
                plan_name = sub_row["plan_name"]
                daily_limit = sub_row["daily_limit"]
                is_pro = plan_id == "pro"

            cur.execute(
                """
                SELECT COUNT(*) as used_today, MIN(attempted_at) as oldest_attempt
                FROM usage_records
                WHERE user_id = %s AND status = 'applied'
                  AND attempted_at >= NOW() - INTERVAL '24 hours'
                """,
                (user_id,),
            )
            usage_row = cur.fetchone()
            used_today = usage_row["used_today"]
            oldest_attempt = usage_row.get("oldest_attempt")

            cur.execute("SELECT signup_plan FROM users WHERE id = %s", (user_id,))
            u_row = cur.fetchone()
            signup_plan = u_row["signup_plan"] if u_row and u_row.get("signup_plan") else "free"

    is_unlimited = is_pro or daily_limit < 0
    remaining_today = 999999 if is_unlimited else max(0, daily_limit - used_today)
    is_quota_exceeded = (not is_unlimited) and (remaining_today <= 0)

    now_ist = datetime.now(IST)
    if oldest_attempt is not None:
        if oldest_attempt.tzinfo is None:
            oldest_attempt = oldest_attempt.replace(tzinfo=timezone.utc)
        reset_dt_ist = oldest_attempt.astimezone(IST) + timedelta(hours=24)
        seconds_until_reset = max(0, int((reset_dt_ist - now_ist).total_seconds()))
    else:
        reset_dt_ist = now_ist + timedelta(hours=24)
        seconds_until_reset = 0

    entitlement = {
        "userId": user_id,
        "planId": plan_id,
        "planName": plan_name,
        "isPro": is_pro,
        "signupPlan": signup_plan,
        "requiresPayment": bool(signup_plan == "pro" and not is_pro),
        "isUnlimited": is_unlimited,
        "dailyLimit": "Unlimited" if is_unlimited else daily_limit,
        "usedToday": used_today,
        "remainingToday": "Unlimited" if is_unlimited else remaining_today,
        "isQuotaExceeded": is_quota_exceeded,
        "usageDateIST": today_ist,
        "nextResetTime": reset_dt_ist.strftime("%Y-%m-%d %H:%M:%S IST"),
        "secondsUntilReset": seconds_until_reset,
    }
    with _cache_lock:
        _ENTITLEMENT_CACHE[user_id] = (time.time(), entitlement)
    return entitlement


def pg_record_user_usage(user_id: int, job_id: Optional[int], platform: str, status: str = "applied") -> int:
    invalidate_pg_user_cache(user_id)
    init_pg_schema()
    today_ist = _get_today_ist()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO usage_records (user_id, job_id, platform, usage_date, status)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (user_id, job_id, platform, today_ist, status),
            )
            rec_id = cur.fetchone()["id"]
        conn.commit()
    return rec_id


def pg_create_pending_payment(user_id: int, plan_id: str, order_id: str, amount_inr: float, provider: str = "razorpay") -> int:
    init_pg_schema()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO payments (user_id, plan_id, provider, order_id, amount_inr, status)
                VALUES (%s, %s, %s, %s, %s, 'CREATED')
                RETURNING id
                """,
                (user_id, plan_id, provider, order_id, amount_inr),
            )
            pid = cur.fetchone()["id"]
        conn.commit()
    return pid


def pg_verify_and_activate_payment(order_id: str, payment_id: str, signature: str, raw_payload: str = "") -> Tuple[bool, str]:
    init_pg_schema()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM payments WHERE order_id = %s", (order_id,))
            pay_row = cur.fetchone()
            if not pay_row:
                return False, f"Order {order_id} not found."
            if pay_row["status"] == "VERIFIED":
                return True, "Payment already verified and active."

            cur.execute(
                """
                UPDATE payments
                SET payment_id = %s, signature = %s, status = 'VERIFIED',
                    verified_at = CURRENT_TIMESTAMP, raw_payload = %s
                WHERE order_id = %s
                """,
                (payment_id, signature, raw_payload, order_id),
            )
            user_id = pay_row["user_id"]
            plan_id = pay_row["plan_id"]
            cur.execute("UPDATE subscriptions SET status = 'superseded', updated_at = CURRENT_TIMESTAMP WHERE user_id = %s AND status = 'active'", (user_id,))
            cur.execute(
                """
                INSERT INTO subscriptions (user_id, plan_id, status, source_payment_id)
                VALUES (%s, %s, 'active', %s)
                """,
                (user_id, plan_id, pay_row["id"]),
            )
            cur.execute("UPDATE quota_alerts SET is_active = 0 WHERE user_id = %s", (user_id,))
        conn.commit()
    return True, "Payment verified and Pro tier activated."


def pg_upgrade_user_subscription(user_id: int, plan_id: str = "pro", order_id: Optional[str] = None, payment_id: Optional[str] = None) -> Tuple[bool, str]:
    init_pg_schema()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE subscriptions SET status = 'superseded', updated_at = CURRENT_TIMESTAMP WHERE user_id = %s AND status = 'active'", (user_id,))
            cur.execute(
                "INSERT INTO subscriptions (user_id, plan_id, status) VALUES (%s, %s, 'active')",
                (user_id, plan_id),
            )
            cur.execute("UPDATE quota_alerts SET is_active = 0 WHERE user_id = %s", (user_id,))
        conn.commit()
    return True, f"Upgraded to {plan_id}"


def pg_record_webhook_event(provider_event_id: str, event_type: str, payload: str) -> bool:
    init_pg_schema()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            try:
                cur.execute(
                    """
                    INSERT INTO webhook_events (provider_event_id, event_type, payload, status)
                    VALUES (%s, %s, %s, 'PROCESSED')
                    """,
                    (provider_event_id, event_type, payload),
                )
                conn.commit()
                return True
            except psycopg.errors.UniqueViolation:
                conn.rollback()
                return False


def pg_get_active_quota_warning(user_id: int = 1) -> Optional[Dict[str, Any]]:
    init_pg_schema()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT * FROM quota_alerts
                WHERE user_id = %s AND is_active = 1
                ORDER BY id DESC LIMIT 1
                """,
                (user_id,),
            )
            row = cur.fetchone()
            return dict(row) if row else None


def pg_clear_quota_warning(user_id: int = 1) -> None:
    init_pg_schema()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE quota_alerts SET is_active = 0 WHERE user_id = %s", (user_id,))
        conn.commit()


def pg_delete_user(user_id: int) -> bool:
    """Permanently delete a user and all associated cloud records from Neon Postgres."""
    init_pg_schema()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM platform_sessions WHERE user_id = %s", (user_id,))
            cur.execute("DELETE FROM quota_alerts WHERE user_id = %s", (user_id,))
            cur.execute("DELETE FROM usage_records WHERE user_id = %s", (user_id,))
            cur.execute("DELETE FROM payments WHERE user_id = %s", (user_id,))
            cur.execute("DELETE FROM subscriptions WHERE user_id = %s", (user_id,))
            cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
            deleted = cur.rowcount > 0
        conn.commit()
    invalidate_pg_user_cache(user_id)
    return deleted


def pg_save_platform_session(user_id: int, platform: str, storage_state_json: str) -> bool:
    """Persist platform browser session (cookies/localStorage) in Neon Postgres."""
    init_pg_schema()
    p_code = platform.lower().strip()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO platform_sessions (user_id, platform, storage_state_json, updated_at)
                VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (user_id, platform)
                DO UPDATE SET storage_state_json = EXCLUDED.storage_state_json,
                              updated_at = CURRENT_TIMESTAMP
                """,
                (user_id, p_code, storage_state_json),
            )
        conn.commit()
    return True


def pg_get_platform_sessions(user_id: int) -> Dict[str, str]:
    """Retrieve all saved platform session JSON strings for a user from Neon Postgres."""
    init_pg_schema()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT platform, storage_state_json FROM platform_sessions WHERE user_id = %s",
                (user_id,),
            )
            rows = cur.fetchall()
            return {r["platform"]: r["storage_state_json"] for r in rows}


def pg_delete_platform_session(user_id: int, platform: str = "all") -> int:
    """Delete one or all saved platform sessions for a user from Neon Postgres."""
    init_pg_schema()
    p_code = platform.lower().strip()
    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            if p_code == "all":
                cur.execute("DELETE FROM platform_sessions WHERE user_id = %s", (user_id,))
            else:
                cur.execute(
                    "DELETE FROM platform_sessions WHERE user_id = %s AND platform = %s",
                    (user_id, p_code),
                )
            count = cur.rowcount
        conn.commit()
    return count
