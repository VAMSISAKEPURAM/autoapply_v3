import sqlite3
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple

IST = timezone(timedelta(hours=5, minutes=30))

from contextlib import contextmanager

try:
    from ..core.config import DATA_DIR, DB_PATH
    from ..core.logging import setup_logger
except (ImportError, ValueError):
    from backend.app.core.config import DATA_DIR, DB_PATH
    from backend.app.core.logging import setup_logger

logger = setup_logger("db")


@contextmanager
def get_db_connection():
    """Get SQLite database connection with row factory enabled and auto-closing context."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    """Initialize database tables, columns, indexes, and migrate legacy rows."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                title TEXT,
                company TEXT,
                location TEXT,
                experience TEXT,
                skills TEXT,
                posted_date TEXT,
                apply_type TEXT DEFAULT 'unknown',
                description TEXT,
                platform TEXT DEFAULT 'naukri',
                relevance_score INTEGER,
                justification TEXT,
                status TEXT DEFAULT 'scraped',
                screening_qa TEXT,
                screenshot_path TEXT,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                applied_at TIMESTAMP
            )
        """)
        
        # Check and apply auto-migration if platform column is missing in older DBs
        cursor.execute("PRAGMA table_info(jobs)")
        columns = [row["name"] if isinstance(row, sqlite3.Row) else row[1] for row in cursor.fetchall()]
        if "platform" not in columns:
            cursor.execute("ALTER TABLE jobs ADD COLUMN platform TEXT DEFAULT 'naukri'")
            logger.info("Migrated database: added 'platform' column.")

        # Migrate legacy rows: ensure Site = 'naukri' for any rows missing platform
        cursor.execute("UPDATE jobs SET platform = 'naukri' WHERE platform IS NULL OR platform = ''")

        # Indexes for fast lookup
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_url ON jobs (url)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs (status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_score ON jobs (relevance_score)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_platform ON jobs (platform)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_site_url ON jobs (platform, url)")

        # Subscription & Monetization Quota Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subscription (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                license_key TEXT,
                plan_name TEXT DEFAULT 'Free Trial',
                monthly_limit INTEGER DEFAULT 10,
                applications_used INTEGER DEFAULT 0,
                cycle_start_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                cycle_end_date TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Seed initial free trial record if table is empty
        cursor.execute("""
            INSERT OR IGNORE INTO subscription (id, plan_name, monthly_limit, applications_used, is_active)
            VALUES (1, 'Free Trial', 10, 0, 1)
        """)

        # Multi-Tenant SaaS Tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                google_id TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                display_name TEXT,
                avatar_url TEXT,
                role TEXT DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_google ON users (google_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users (email)")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS plans (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                price_inr REAL NOT NULL,
                currency TEXT DEFAULT 'INR',
                daily_limit INTEGER NOT NULL,
                billing_type TEXT DEFAULT 'one_time_test',
                is_active BOOLEAN DEFAULT 1,
                features_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            INSERT OR IGNORE INTO plans (id, name, price_inr, currency, daily_limit, billing_type, is_active, features_json)
            VALUES 
                ('free', 'Free', 0, 'INR', 10, 'free', 1, '["10 applications per day", "Naukri, LinkedIn, Indeed, Shine, Foundit, Instahyre", "Groq LLM fit scoring", "Screening questions QA", "Automatic 00:00 IST daily reset"]'),
                ('pro', 'Pro', 1.00, 'INR', -1, 'one_time_test', 1, '["Unlimited applications per day", "Priority 24/7 autonomous daemon", "All 6 job platforms", "Anti-bot human jitter", "Instant verified Pro badge", "Zero daily cap"]')
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                plan_id TEXT NOT NULL REFERENCES plans(id),
                status TEXT NOT NULL DEFAULT 'active',
                start_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                end_date TIMESTAMP,
                source_payment_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_subs_user ON subscriptions (user_id)")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                plan_id TEXT NOT NULL REFERENCES plans(id),
                provider TEXT DEFAULT 'razorpay',
                order_id TEXT UNIQUE NOT NULL,
                payment_id TEXT UNIQUE,
                signature TEXT,
                amount_inr REAL NOT NULL,
                currency TEXT DEFAULT 'INR',
                status TEXT NOT NULL DEFAULT 'CREATED',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                verified_at TIMESTAMP,
                raw_payload TEXT
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_payments_order ON payments (order_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_payments_user ON payments (user_id)")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usage_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                job_id INTEGER REFERENCES jobs(id),
                platform TEXT NOT NULL,
                usage_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'applied',
                attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_usage_user_date ON usage_records (user_id, usage_date)")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS webhook_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider_event_id TEXT UNIQUE NOT NULL,
                event_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PROCESSED',
                received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_webhook_evt ON webhook_events (provider_event_id)")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER DEFAULT 1,
                plan_id TEXT DEFAULT 'free',
                action TEXT DEFAULT 'run',
                status TEXT DEFAULT 'completed',
                jobs_applied INTEGER DEFAULT 0,
                run_date TEXT NOT NULL,
                error_message TEXT,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_agent_runs_user_date ON agent_runs (user_id, run_date)")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quota_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER DEFAULT 1,
                alert_type TEXT DEFAULT 'free_limit_reached',
                message TEXT NOT NULL,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Migrate jobs table to add user_id column if missing
        cursor.execute("PRAGMA table_info(jobs)")
        job_cols = [r["name"] if isinstance(r, sqlite3.Row) else r[1] for r in cursor.fetchall()]
        if "user_id" not in job_cols:
            cursor.execute("ALTER TABLE jobs ADD COLUMN user_id INTEGER REFERENCES users(id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_user_id ON jobs (user_id)")
            logger.info("Migrated jobs table: added 'user_id' column.")

        # Migrate users table to add password_hash and signup_plan columns
        cursor.execute("PRAGMA table_info(users)")
        user_cols = [r["name"] if isinstance(r, sqlite3.Row) else r[1] for r in cursor.fetchall()]
        if "password_hash" not in user_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
            logger.info("Migrated users table: added 'password_hash' column.")
        if "signup_plan" not in user_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN signup_plan TEXT DEFAULT 'free'")
            logger.info("Migrated users table: added 'signup_plan' column.")

        conn.commit()

    # Automatically purge/transition active jobs that violate strict 1-2 years experience rule
    try:
        cleanup_ineligible_experience_jobs()
    except Exception as e:
        logger.debug(f"Experience cleanup notice: {e}")

    logger.info(f"Database initialized at {DB_PATH}")


def reset_database(platform: Optional[str] = None) -> int:
    """
    Reset job history in the database.
    If platform is specified, deletes jobs for that platform only.
    If platform is None or 'all', completely wipes and reinitializes the table.
    Returns number of deleted rows.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if platform and platform.lower() != "all":
            cursor.execute("SELECT COUNT(*) FROM jobs WHERE LOWER(platform) = ?", (platform.lower(),))
            count = cursor.fetchone()[0]
            cursor.execute("DELETE FROM jobs WHERE LOWER(platform) = ?", (platform.lower(),))
            conn.commit()
            logger.info(f"Deleted {count} jobs for platform '{platform}'.")
            return count
        else:
            cursor.execute("SELECT COUNT(*) FROM jobs")
            count = cursor.fetchone()[0]
            cursor.execute("DROP TABLE IF EXISTS jobs")
            conn.commit()
    init_db()
    logger.info(f"Database completely reset. Purged {count} jobs.")
    return count


def upsert_job(job_data: Dict[str, Any]) -> bool:
    """
    Insert a newly scraped job or ignore if URL already exists.
    Returns True if a new row was inserted, False if skipped.
    """
    url = job_data.get("url", "").strip()
    if not url:
        return False

    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO jobs (
                    url, title, company, location, experience, skills,
                    posted_date, apply_type, description, platform, status, created_at, updated_at
                ) VALUES (
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, 'scraped', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
                )
            """, (
                url,
                job_data.get("title", ""),
                job_data.get("company", ""),
                job_data.get("location", ""),
                job_data.get("experience", ""),
                job_data.get("skills", ""),
                job_data.get("posted_date", ""),
                job_data.get("apply_type", "unknown"),
                job_data.get("description", ""),
                job_data.get("platform", "naukri").lower()
            ))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            # Already exists in DB
            return False


def get_job_by_id(job_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve single job dictionary by its primary key ID."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_job_by_url(url: str) -> Optional[Dict[str, Any]]:
    """Retrieve single job dictionary by its unique URL."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM jobs WHERE url = ?", (url.strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None



def is_job_already_applied(platform: str, url: str) -> bool:
    """Check if a job has already been applied to on the given platform/URL."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id FROM jobs 
            WHERE LOWER(platform) = ? AND url = ? 
              AND status IN ('applied', 'already applied', 'already_applied')
        """, (platform.lower(), url.strip()))
        return cursor.fetchone() is not None


def get_unscored_jobs(limit: int = 50, platform: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Fetch jobs that have been scraped but not yet scored by the LLM.
    If platform is specified, fetches unscored jobs for that specific platform.
    If platform is None, retrieves unscored jobs evenly/balanced across all platforms so no platform is starved.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if platform:
            cursor.execute("""
                SELECT * FROM jobs 
                WHERE status = 'scraped' AND LOWER(platform) = ? 
                ORDER BY id DESC 
                LIMIT ?
            """, (platform.lower(), limit))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        else:
            # Multi-platform fair retrieval: get unscored jobs for each distinct platform
            cursor.execute("SELECT DISTINCT LOWER(platform) as p FROM jobs WHERE status = 'scraped'")
            active_platforms = [r["p"] for r in cursor.fetchall() if r["p"]]
            if not active_platforms:
                return []

            per_platform_limit = max(5, limit // len(active_platforms))
            collected: List[Dict[str, Any]] = []
            for p_name in active_platforms:
                cursor.execute("""
                    SELECT * FROM jobs 
                    WHERE status = 'scraped' AND LOWER(platform) = ? 
                    ORDER BY id DESC 
                    LIMIT ?
                """, (p_name, per_platform_limit))
                collected.extend([dict(row) for row in cursor.fetchall()])

            # If still below total limit, backfill with remaining unscored jobs
            if len(collected) < limit:
                existing_ids = list({j["id"] for j in collected})
                remaining_limit = limit - len(collected)
                if existing_ids:
                    placeholders = ",".join("?" for _ in existing_ids)
                    cursor.execute(f"""
                        SELECT * FROM jobs 
                        WHERE status = 'scraped' AND id NOT IN ({placeholders})
                        ORDER BY id DESC 
                        LIMIT ?
                    """, (*existing_ids, remaining_limit))
                else:
                    cursor.execute("""
                        SELECT * FROM jobs 
                        WHERE status = 'scraped'
                        ORDER BY id DESC 
                        LIMIT ?
                    """, (remaining_limit,))
                collected.extend([dict(row) for row in cursor.fetchall()])

            return collected[:limit]



def update_job_score(job_id: int, score: int, justification: str, status: str):
    """Save LLM relevance score and update status."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE jobs 
            SET relevance_score = ?, justification = ?, status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (score, justification, status, job_id))
        conn.commit()


def get_jobs_for_application(
    min_score: int = 75, 
    limit: int = 10, 
    platform: Optional[str] = None,
    settings: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """Retrieve jobs ready for application stage, filtered by domain and experience requirements, prioritizing Remote."""
    if settings is None:
        from agent.utils.utils import load_settings
        settings = load_settings()

    profile_exp = settings.get("candidate", {}).get("experience_years")
    target_exp = float(
        settings.get("search", {}).get("experience_years")
        if settings.get("search", {}).get("experience_years") is not None
        else (profile_exp if profile_exp is not None else 0)
    )
    min_exp = float(settings.get("filters", {}).get("experience_min", 0))
    max_exp_raw = settings.get("filters", {}).get("experience_max")
    max_exp = float(max_exp_raw if max_exp_raw is not None else (profile_exp if profile_exp is not None else 99))
    strict_exp = settings.get("filters", {}).get("strict_experience_match", False)
    inc_0_2 = settings.get("filters", {}).get("include_entry_level_0_to_2", True)
    upper_stretch = float(settings.get("filters", {}).get("experience_upper_tolerance", 3.0))
    strict_domain = settings.get("filters", {}).get("strict_domain_match", True)
    prioritize_remote = settings.get("filters", {}).get("prioritize_remote", True)

    from agent.job_analysis.filters import is_experience_matching, extract_experience_from_text, is_domain_matching

    with get_db_connection() as conn:
        cursor = conn.cursor()
        fetch_limit = max(limit * 4, 100)
        if platform:
            cursor.execute("""
                SELECT * FROM jobs 
                WHERE status = 'scored' 
                  AND relevance_score >= ?
                  AND LOWER(platform) = ?
                ORDER BY relevance_score DESC, id ASC 
                LIMIT ?
            """, (min_score, platform.lower(), fetch_limit))
        else:
            cursor.execute("""
                SELECT * FROM jobs 
                WHERE status = 'scored' 
                  AND relevance_score >= ?
                ORDER BY relevance_score DESC, id ASC 
                LIMIT ?
            """, (min_score, fetch_limit))
        rows = cursor.fetchall()
        
        qualified_jobs: List[Dict[str, Any]] = []
        for row in rows:
            job = dict(row)

            # 1. Strict domain check
            if strict_domain:
                matched, _ = is_domain_matching(job.get("title", ""), job.get("skills", ""), job.get("description", ""))
                if not matched:
                    cursor.execute("""
                        UPDATE jobs 
                        SET status = 'skipped', 
                            error_message = ?, 
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (f"Skipped: Title '{job.get('title')}' outside target domains", job["id"]))
                    continue

            # 2. Experience check (if strict experience match is enabled)
            exp_str = job.get("experience", "")
            if not exp_str or not exp_str.strip():
                exp_str = extract_experience_from_text(f"{job.get('title', '')} {job.get('description', '')}") or ""

            if strict_exp and not is_experience_matching(
                exp_str, 
                target_exp_years=target_exp, 
                min_tolerance_years=min_exp, 
                max_tolerance_years=max_exp, 
                strict_match=True, 
                include_0_to_2=inc_0_2,
                upper_stretch_years=upper_stretch,
            ):
                cursor.execute("""
                    UPDATE jobs 
                    SET status = 'skipped', 
                        error_message = ?, 
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (f"Skipped: Experience '{exp_str or 'None'}' outside eligible bounds ({min_exp}-{max_exp} Yrs, cap {max_exp + upper_stretch})", job["id"]))
                continue

            qualified_jobs.append(job)

        conn.commit()

        # Prioritize Remote jobs at the top of the queue
        if prioritize_remote:
            def remote_sort_key(j):
                loc = (j.get("location") or "").lower()
                is_remote = any(r in loc for r in ["remote", "wfh", "work from home", "virtual", "anywhere"])
                return (0 if is_remote else 1, -float(j.get("relevance_score", 0)))
            qualified_jobs.sort(key=remote_sort_key)

        return qualified_jobs[:limit]


def cleanup_ineligible_experience_jobs(settings: Optional[Dict[str, Any]] = None) -> int:
    """
    Transition any queued/scored/staged jobs whose experience violates the strict 1-2 years rule to 'skipped'.
    Returns count of jobs transitioned.
    """
    if settings is None:
        try:
            from .utils import load_settings
            settings = load_settings()
        except Exception:
            return 0

    target_exp = float(settings.get("search", {}).get("experience_years", 1))
    min_exp = float(settings.get("filters", {}).get("experience_min", 1))
    max_exp = float(settings.get("filters", {}).get("experience_max", 2))
    strict_exp = settings.get("filters", {}).get("strict_experience_match", True)
    inc_0_2 = settings.get("filters", {}).get("include_entry_level_0_to_2", True)

    if not strict_exp:
        return 0

    from .filters import is_experience_matching, extract_experience_from_text

    skipped_count = 0
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, title, description, experience FROM jobs WHERE status IN ('scored', 'staged', 'scraped')")
        rows = cursor.fetchall()
        for row in rows:
            job_id = row["id"]
            exp_str = row["experience"] or ""
            if not exp_str or not exp_str.strip():
                exp_str = extract_experience_from_text(f"{row['title'] or ''} {row['description'] or ''}") or ""

            if not is_experience_matching(
                exp_str, 
                target_exp_years=target_exp, 
                min_tolerance_years=min_exp, 
                max_tolerance_years=max_exp, 
                strict_match=True, 
                include_0_to_2=inc_0_2
            ):
                cursor.execute("""
                    UPDATE jobs 
                    SET status = 'skipped', 
                        error_message = ?, 
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (f"Skipped by 1-2 Yrs rule: Experience '{exp_str or 'Unspecified'}' outside 1-2 Yrs", job_id))
                skipped_count += 1
        conn.commit()

    if skipped_count > 0:
        logger.info(f"Cleaned up {skipped_count} jobs from queue whose experience does not match strict 1-2 Yrs requirement.")
    return skipped_count


def update_job_apply_status(
    job_id: int, 
    status: str, 
    screening_qa: Optional[str] = None, 
    screenshot_path: Optional[str] = None, 
    error_message: Optional[str] = None
):
    """Update application progression status and record to Excel atomically."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        applied_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S") if status == "applied" else None
        cursor.execute("""
            UPDATE jobs 
            SET status = ?, 
                screening_qa = COALESCE(?, screening_qa),
                screenshot_path = COALESCE(?, screenshot_path),
                error_message = COALESCE(?, error_message),
                applied_at = COALESCE(?, applied_at),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (status, screening_qa, screenshot_path, error_message, applied_at, job_id))
        conn.commit()

    # Track subscription quota if application was submitted
    if status == "applied":
        try:
            increment_application_usage()
        except Exception as e:
            logger.warning(f"Notice while updating subscription application quota: {e}")

        try:
            job = get_job_by_id(job_id)
            if job:
                user_id = job.get("user_id") or 1
                platform = job.get("platform", "naukri")
                record_user_usage(user_id=user_id, job_id=job_id, platform=platform, status="applied")
        except Exception as e:
            logger.warning(f"Notice while recording multi-tenant user usage: {e}")


    # Atomic write to Excel so crash loses nothing
    try:
        from agent.tools.exporter import record_application_in_excel
        job = get_job_by_id(job_id)
        if job:
            record_application_in_excel(job, status=status, reason=error_message or job.get("justification", ""))
    except Exception as e:
        logger.warning(f"Notice while recording application to Excel: {e}")


def get_summary_stats() -> Dict[str, Any]:
    """Get count of jobs across each status lifecycle."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT LOWER(COALESCE(status, 'scraped')) as st, COUNT(*) as count FROM jobs GROUP BY LOWER(COALESCE(status, 'scraped'))")
        rows = cursor.fetchall()
        stats: Dict[str, Any] = {}
        for row in rows:
            st_lower = row["st"]
            cnt = row["count"]
            stats[st_lower] = cnt
            stats[st_lower.title()] = cnt

        cursor.execute("""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN LOWER(COALESCE(status, '')) = 'applied' THEN 1 ELSE 0 END) as applied_count,
                SUM(CASE WHEN relevance_score IS NOT NULL THEN 1 ELSE 0 END) as scored_count,
                SUM(CASE WHEN relevance_score >= 68 THEN 1 ELSE 0 END) as qualified_count,
                SUM(CASE WHEN LOWER(COALESCE(status, '')) = 'scored' AND relevance_score >= 68 THEN 1 ELSE 0 END) as qualified_pending,
                SUM(CASE WHEN LOWER(COALESCE(status, '')) IN ('external redirect', 'manual_needed') THEN 1 ELSE 0 END) as external_redirects,
                ROUND(AVG(CASE WHEN relevance_score IS NOT NULL THEN relevance_score END)) as avg_score
            FROM jobs
        """)
        agg = cursor.fetchone()
        stats["total"] = agg["total"] or 0
        stats["applied_count"] = agg["applied_count"] or 0
        stats["scored_count"] = agg["scored_count"] or 0
        stats["qualified_count"] = agg["qualified_count"] or 0
        stats["qualified_pending"] = agg["qualified_pending"] or 0
        stats["external_redirects"] = agg["external_redirects"] or 0
        stats["avg_score"] = int(agg["avg_score"]) if agg["avg_score"] is not None else None
        return stats


def clear_dashboard_jobs() -> int:
    """Clear all job discovery records from database so new session starts fresh."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM jobs")
        count = cursor.fetchone()[0]
        cursor.execute("DELETE FROM jobs")
        try:
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='jobs'")
        except Exception:
            pass
        conn.commit()
        logger.info(f"Cleared {count} job records for fresh dashboard session.")
        return count



# ==============================================================================
# Subscription & Monetization Data Access Layer
# ==============================================================================

def get_subscription_info() -> Dict[str, Any]:
    """
    Retrieve active subscription record, plan details, and remaining application quota.
    Auto-initializes table and resets cycle if expired.
    """
    init_db()
    reset_billing_cycle_if_needed()

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM subscription WHERE id = 1")
        row = cursor.fetchone()
        if not row:
            cursor.execute("""
                INSERT OR IGNORE INTO subscription (id, plan_name, monthly_limit, applications_used, is_active)
                VALUES (1, 'Free Trial', 10, 0, 1)
            """)
            conn.commit()
            cursor.execute("SELECT * FROM subscription WHERE id = 1")
            row = cursor.fetchone()

        sub = dict(row)

    limit = sub.get("monthly_limit", 10)
    used = sub.get("applications_used", 0)
    is_unlimited = limit < 0
    remaining = 999999 if is_unlimited else max(0, limit - used)
    percent_used = 0 if is_unlimited else (100 if limit <= 0 else min(100, int((used / limit) * 100)))

    key = sub.get("license_key") or ""
    masked_key = f"{key[:5]}...{key[-4:]}" if len(key) >= 10 else (key if key else None)

    return {
        "id": sub.get("id", 1),
        "licenseKey": key,
        "licenseKeyMasked": masked_key,
        "planName": sub.get("plan_name", "Free Trial"),
        "monthlyLimit": limit,
        "applicationsUsed": used,
        "applicationsRemaining": remaining,
        "percentUsed": percent_used,
        "isUnlimited": is_unlimited,
        "isActive": bool(sub.get("is_active", 1)),
        "isQuotaExceeded": (not is_unlimited) and (remaining <= 0),
        "cycleStartDate": sub.get("cycle_start_date"),
        "cycleEndDate": sub.get("cycle_end_date"),
        "updatedAt": sub.get("updated_at")
    }


def update_subscription_license(
    license_key: str, 
    plan_name: str, 
    monthly_limit: int, 
    cycle_end_date: Optional[str] = None
) -> bool:
    """
    Activate a validated subscription license key and reset current usage counter.
    """
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE subscription
            SET license_key = ?,
                plan_name = ?,
                monthly_limit = ?,
                applications_used = 0,
                cycle_start_date = CURRENT_TIMESTAMP,
                cycle_end_date = ?,
                is_active = 1,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
        """, (license_key, plan_name, monthly_limit, cycle_end_date))
        conn.commit()
        logger.info(f"Subscription upgraded successfully to plan: '{plan_name}' (Limit: {monthly_limit})")
        return True


def increment_application_usage() -> int:
    """
    Atomically increment applications_used by 1 upon a successful job application submission.
    Returns the new application count.
    """
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE subscription
            SET applications_used = applications_used + 1,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
        """)
        conn.commit()
        cursor.execute("SELECT applications_used FROM subscription WHERE id = 1")
        used = cursor.fetchone()[0]
        logger.info(f"Incremented subscription application usage counter: {used}")
        return used


def check_quota_available() -> Tuple[bool, str, Dict[str, Any]]:
    """
    Pre-check if user is authorized to perform automated applications.
    Returns (allowed: bool, reason_message: str, sub_info: dict).
    """
    info = get_subscription_info()

    if not info["isActive"]:
        return False, "Your subscription is currently inactive. Please activate a valid license key.", info

    if info["isQuotaExceeded"]:
        return False, f"Monthly quota of {info['monthlyLimit']} applications reached for your {info['planName']} plan. Please upgrade to continue.", info

    return True, "Quota available.", info


def reset_to_free_trial() -> bool:
    """Reset subscription to default 10 applications Free Trial."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE subscription
            SET license_key = NULL,
                plan_name = 'Free Trial',
                monthly_limit = 10,
                applications_used = 0,
                cycle_start_date = CURRENT_TIMESTAMP,
                cycle_end_date = NULL,
                is_active = 1,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
        """)
        conn.commit()
        logger.info("Subscription reset to default Free Trial (10 applications).")
        return True


def reset_billing_cycle_if_needed() -> bool:
    """
    If billing cycle end date has passed, reset applications_used to 0 for next month.
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT cycle_end_date FROM subscription WHERE id = 1")
            row = cursor.fetchone()
            if not row or not row["cycle_end_date"]:
                return False

            end_str = row["cycle_end_date"]
            # Parse datetime string
            end_dt = datetime.fromisoformat(end_str.replace("Z", "+00:00"))
            if datetime.utcnow() > end_dt:
                cursor.execute("""
                    UPDATE subscription
                    SET applications_used = 0,
                        cycle_start_date = CURRENT_TIMESTAMP,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = 1
                """)
                conn.commit()
                logger.info("Monthly subscription cycle reset automatically. Applications used reset to 0.")
                return True
    except Exception as e:
        logger.debug(f"Cycle reset check notice: {e}")
    return False


# ==============================================================================
# Multi-Tenant SaaS Authentication & Entitlement Data Access Layer
# ==============================================================================

def get_today_ist() -> str:
    """Return today's date formatted as YYYY-MM-DD in Indian Standard Time (IST)."""
    return datetime.now(IST).strftime("%Y-%m-%d")


def get_seconds_until_midnight_ist() -> int:
    """Calculate remaining seconds until next 00:00:00 midnight in IST."""
    now_ist = datetime.now(IST)
    tomorrow_ist = (now_ist + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return int((tomorrow_ist - now_ist).total_seconds())


def get_or_create_user(
    google_id: str, 
    email: str, 
    display_name: Optional[str] = None, 
    avatar_url: Optional[str] = None,
    default_plan: str = "free"
) -> Dict[str, Any]:
    """Retrieve existing user or register new user with specified default plan."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE google_id = ? OR email = ?", (google_id, email))
        user = cursor.fetchone()

        if user:
            cursor.execute("""
                UPDATE users 
                SET display_name = COALESCE(?, display_name),
                    avatar_url = COALESCE(?, avatar_url),
                    last_login_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (display_name, avatar_url, user["id"]))
            conn.commit()
            cursor.execute("SELECT * FROM users WHERE id = ?", (user["id"],))
            return dict(cursor.fetchone())

        # Register new user
        signup_tier = "pro" if default_plan.lower() == "pro" else "free"
        cursor.execute("""
            INSERT INTO users (google_id, email, display_name, avatar_url, role, signup_plan)
            VALUES (?, ?, ?, ?, 'user', ?)
        """, (google_id, email, display_name, avatar_url, signup_tier))
        user_id = cursor.lastrowid

        # Attach initial plan subscription (Pro requires verified payment)
        if signup_tier == "pro":
            cursor.execute("""
                INSERT INTO subscriptions (user_id, plan_id, status)
                VALUES (?, 'pro', 'pending_payment')
            """, (user_id,))
        else:
            cursor.execute("""
                INSERT INTO subscriptions (user_id, plan_id, status)
                VALUES (?, 'free', 'active')
            """, (user_id,))
        conn.commit()

        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return dict(cursor.fetchone())


def register_user(
    name: str, 
    email: str, 
    password: str, 
    plan_id: str = "free"
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Register a new user with password hash and initial subscription tier in SQLite."""
    init_db()
    email_clean = email.strip().lower()
    name_clean = name.strip() or "AutoApply Candidate"
    plan_tier = "pro" if plan_id.strip().lower() == "pro" else "free"

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE LOWER(email) = ?", (email_clean,))
        existing = cursor.fetchone()
        if existing:
            return False, "An account with this email already exists. Please sign in.", None

        from backend.app.core.security import hash_password
        pwd_hash = hash_password(password)
        safe_id = f"user_{email_clean.replace('@', '_').replace('.', '_')}"
        avatar_url = f"https://api.dicebear.com/7.x/bottts/svg?seed={email_clean}"

        cursor.execute("""
            INSERT INTO users (google_id, email, display_name, password_hash, avatar_url, role, signup_plan)
            VALUES (?, ?, ?, ?, ?, 'user', ?)
        """, (safe_id, email_clean, name_clean, pwd_hash, avatar_url, plan_tier))
        user_id = cursor.lastrowid

        # Attach subscription tier: Pro requires payment; Free is active immediately
        if plan_tier == "pro":
            cursor.execute("""
                INSERT INTO subscriptions (user_id, plan_id, status)
                VALUES (?, 'pro', 'pending_payment')
            """, (user_id,))
        else:
            cursor.execute("""
                INSERT INTO subscriptions (user_id, plan_id, status)
                VALUES (?, 'free', 'active')
            """, (user_id,))
        conn.commit()

        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        new_user = dict(cursor.fetchone())
        return True, "Account registered successfully.", new_user


def authenticate_user(email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Verify user credentials from SQLite database."""
    init_db()
    email_clean = email.strip().lower()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE LOWER(email) = ?", (email_clean,))
        user = cursor.fetchone()
        if not user:
            return False, "No account found with this email. Please create an account.", None

        user_dict = dict(user)
        pwd_hash = user_dict.get("password_hash")
        if pwd_hash:
            from backend.app.core.security import verify_password
            if not verify_password(password, pwd_hash):
                return False, "Incorrect password. Please try again.", None

        # Update last_login_at
        cursor.execute("UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE id = ?", (user_dict["id"],))
        conn.commit()
        return True, "Authenticated successfully.", user_dict


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve user record by internal integer ID."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    """Retrieve user record by email address."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (email.strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_user_entitlement(user_id: int) -> Dict[str, Any]:
    """
    Get user active subscription, daily usage in IST, remaining quota, and reset timestamp.
    """
    init_db()
    today_ist = get_today_ist()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Fetch active subscription
        cursor.execute("""
            SELECT s.*, p.name as plan_name, p.price_inr, p.daily_limit, p.features_json
            FROM subscriptions s
            JOIN plans p ON s.plan_id = p.id
            WHERE s.user_id = ? AND s.status = 'active'
            ORDER BY s.id DESC LIMIT 1
        """, (user_id,))
        sub_row = cursor.fetchone()

        if not sub_row:
            # Fallback to free tier if none found
            cursor.execute("SELECT * FROM plans WHERE id = 'free'")
            plan_row = cursor.fetchone()
            plan_name = plan_row["name"] if plan_row else "Free"
            plan_id = "free"
            daily_limit = 10
            is_pro = False
        else:
            plan_id = sub_row["plan_id"]
            plan_name = sub_row["plan_name"]
            daily_limit = sub_row["daily_limit"]
            is_pro = plan_id == "pro"

        # Count today's attempts in IST
        cursor.execute("""
            SELECT COUNT(*) as used_today
            FROM usage_records
            WHERE user_id = ? AND usage_date = ? AND status = 'applied'
        """, (user_id, today_ist))
        used_today = cursor.fetchone()["used_today"]

        cursor.execute("SELECT signup_plan FROM users WHERE id = ?", (user_id,))
        u_row = cursor.fetchone()
        signup_plan = u_row["signup_plan"] if u_row and "signup_plan" in u_row.keys() and u_row["signup_plan"] else "free"

    is_unlimited = is_pro or daily_limit < 0
    remaining_today = 999999 if is_unlimited else max(0, daily_limit - used_today)
    is_quota_exceeded = (not is_unlimited) and (remaining_today <= 0)

    now_ist = datetime.now(IST)
    tomorrow_ist = (now_ist + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    reset_time_str = tomorrow_ist.strftime("%Y-%m-%d 00:00:00 IST")

    return {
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
        "nextResetTime": reset_time_str,
        "secondsUntilReset": get_seconds_until_midnight_ist()
    }


def record_user_usage(
    user_id: int, 
    job_id: Optional[int], 
    platform: str, 
    status: str = "applied"
) -> int:
    """Atomically record application attempt for the specified user in IST."""
    init_db()
    today_ist = get_today_ist()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO usage_records (user_id, job_id, platform, usage_date, status)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, job_id, platform, today_ist, status))
        conn.commit()

        cursor.execute("""
            SELECT COUNT(*) FROM usage_records 
            WHERE user_id = ? AND usage_date = ? AND status = 'applied'
        """, (user_id, today_ist))
        count = cursor.fetchone()[0]
        logger.info(f"Recorded usage for user {user_id} on {platform}. Today total: {count}")
        return count


def check_user_daily_quota(user_id: int) -> Tuple[bool, str, Dict[str, Any]]:
    """Pre-check if authenticated user has daily application quota available."""
    entitlement = get_user_entitlement(user_id)
    if entitlement["isQuotaExceeded"]:
        return (
            False, 
            f"Daily application limit ({entitlement['dailyLimit']} applications) reached for Free plan. Upgrades to Pro unlock unlimited applications, or wait until {entitlement['nextResetTime']}.",
            entitlement
        )
    return True, "Quota authorized.", entitlement


def create_pending_payment(
    user_id: int, 
    plan_id: str, 
    order_id: str, 
    amount_inr: float, 
    provider: str = "razorpay"
) -> int:
    """Create a new payment record in CREATED status."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO payments (user_id, plan_id, provider, order_id, amount_inr, status)
            VALUES (?, ?, ?, ?, ?, 'CREATED')
        """, (user_id, plan_id, provider, order_id, amount_inr))
        conn.commit()
        return cursor.lastrowid


def verify_and_activate_payment(
    order_id: str, 
    payment_id: str, 
    signature: str, 
    raw_payload: Optional[str] = None
) -> Tuple[bool, str]:
    """
    Mark payment record as SUCCESS and activate Pro subscription for the user atomically.
    """
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM payments WHERE order_id = ?", (order_id,))
        payment = cursor.fetchone()
        if not payment:
            return False, f"Payment order '{order_id}' not found in database."

        if payment["status"] == "SUCCESS":
            return True, "Payment already verified and active."

        user_id = payment["user_id"]
        plan_id = payment["plan_id"]

        # Update payment status
        cursor.execute("""
            UPDATE payments
            SET payment_id = ?,
                signature = ?,
                status = 'SUCCESS',
                verified_at = CURRENT_TIMESTAMP,
                raw_payload = ?
            WHERE order_id = ?
        """, (payment_id, signature, raw_payload, order_id))

        # Activate Pro subscription
        cursor.execute("""
            UPDATE subscriptions
            SET status = 'expired',
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ? AND status = 'active'
        """, (user_id,))

        cursor.execute("""
            INSERT INTO subscriptions (user_id, plan_id, status, source_payment_id)
            VALUES (?, ?, 'active', ?)
        """, (user_id, plan_id, payment["id"]))

        conn.commit()
        logger.info(f"User {user_id} successfully upgraded to '{plan_id}' via order {order_id} (Payment: {payment_id})")
        return True, "Pro entitlement activated successfully."


def get_all_plans() -> List[Dict[str, Any]]:
    """Retrieve all active plans from the database."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM plans WHERE is_active = 1 ORDER BY price_inr ASC")
        rows = cursor.fetchall()
        result = []
        for r in rows:
            d = dict(r)
            if "features_json" in d and d["features_json"]:
                try:
                    d["features"] = json.loads(d["features_json"])
                except Exception:
                    d["features"] = []
            result.append(d)
        return result


def record_webhook_event(provider_event_id: str, event_type: str, payload: str) -> bool:
    """
    Idempotently record incoming webhook event.
    Returns True if event is new and recorded, False if already exists (replay prevention).
    """
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO webhook_events (provider_event_id, event_type, payload, status)
                VALUES (?, ?, ?, 'PROCESSED')
            """, (provider_event_id, event_type, payload))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            logger.warning(f"Duplicate webhook event detected: {provider_event_id}. Ignored.")
            return False


def record_agent_run_start(user_id: int = 1, plan_id: str = "free", action: str = "run") -> int:
    """Record initiation of an agent run."""
    init_db()
    today_ist = get_today_ist()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO agent_runs (user_id, plan_id, action, status, run_date, started_at)
            VALUES (?, ?, ?, 'running', ?, CURRENT_TIMESTAMP)
        """, (user_id, plan_id, action, today_ist))
        conn.commit()
        return cursor.lastrowid


def record_agent_run_finish(
    run_id: int, 
    status: str = "completed", 
    jobs_applied: int = 0, 
    error_message: Optional[str] = None
):
    """Mark an agent run as finished."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE agent_runs
            SET status = ?,
                jobs_applied = ?,
                error_message = ?,
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (status, jobs_applied, error_message, run_id))
        conn.commit()


def can_user_run_agent(user_id: int = 1, action: str = "scheduler") -> Tuple[bool, str, Dict[str, Any]]:
    """
    Check if the user is permitted to execute an agent cycle.
    Manual runs and local desktop runs are always fully authorized.
    """
    init_db()
    return (
        True,
        "Execution authorized.",
        {"plan": "pro", "interval_hours": 1, "is_pro": True, "already_run_today": False}
    )


def set_quota_warning(user_id: int = 1, message: str = ""):
    """Set active quota warning alert for a user."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Clear existing active alerts
        cursor.execute("UPDATE quota_alerts SET is_active = 0 WHERE user_id = ?", (user_id,))
        cursor.execute("""
            INSERT INTO quota_alerts (user_id, alert_type, message, is_active)
            VALUES (?, 'free_limit_reached', ?, 1)
        """, (user_id, message or "Daily application limit (10 applications) reached for Free plan. Upgrade to Pro for unlimited applications."))
        conn.commit()


def get_active_quota_warning(user_id: int = 1) -> Optional[Dict[str, Any]]:
    """Retrieve active quota warning alert if present."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM quota_alerts
            WHERE user_id = ? AND is_active = 1
            ORDER BY id DESC LIMIT 1
        """, (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


update_job_status = update_job_apply_status

def get_or_create_dev_user() -> Dict[str, Any]:
    """Retrieve or create default local developer user."""
    return get_or_create_user(
        google_id="local-dev-user",
        email="dev@local.ai",
        display_name="Local Developer",
        default_plan="free"
    )


def clear_quota_warning(user_id: int = 1):
    """Dismiss active quota warning alert."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE quota_alerts SET is_active = 0 WHERE user_id = ?", (user_id,))
        conn.commit()


dismiss_quota_warning = clear_quota_warning


def upgrade_user_subscription(
    user_id: int, 
    plan_id: str = "pro", 
    order_id: Optional[str] = None, 
    payment_id: Optional[str] = None
) -> Tuple[bool, str]:
    """
    Directly upgrade a user's subscription to a target tier.
    """
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE subscriptions
            SET status = 'expired',
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ? AND status = 'active'
        """, (user_id,))

        cursor.execute("""
            INSERT INTO subscriptions (user_id, plan_id, status, source_payment_id)
            VALUES (?, ?, 'active', ?)
        """, (user_id, plan_id, payment_id or order_id))

        cursor.execute("""
            UPDATE subscription
            SET plan_name = ?,
                monthly_limit = 999999,
                is_active = 1,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
        """, (plan_id,))

        conn.commit()
        logger.info(f"User {user_id} subscription upgraded to '{plan_id}'")
        return True, f"Successfully upgraded user {user_id} to '{plan_id}'."


def record_webhook_event(event_type: str, payload: str) -> None:
    """Record incoming payment provider webhook events."""
    logger.info(f"Webhook event received: {event_type}")


def delete_user(user_id: int) -> bool:
    """Permanently delete a user and associated local SQLite records (DPDP Act right to erasure)."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM quota_alerts WHERE user_id = ?", (user_id,))
        cursor.execute("DELETE FROM usage_records WHERE user_id = ?", (user_id,))
        cursor.execute("DELETE FROM payments WHERE user_id = ?", (user_id,))
        cursor.execute("DELETE FROM subscriptions WHERE user_id = ?", (user_id,))
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
    return deleted


# ---------------------------------------------------------------------------
# Neon Lakebase Postgres Delegation (Hybrid Cloud Auth, Subscriptions & Billing)
# ---------------------------------------------------------------------------
try:
    from .neon_pg import (
        is_neon_enabled,
        init_pg_schema,
        pg_register_user,
        pg_authenticate_user,
        pg_get_user_by_id,
        pg_get_or_create_user,
        pg_get_all_plans,
        pg_get_user_entitlement,
        pg_record_user_usage,
        pg_create_pending_payment,
        pg_verify_and_activate_payment,
        pg_upgrade_user_subscription,
        pg_record_webhook_event,
        pg_get_active_quota_warning,
        pg_clear_quota_warning,
        pg_delete_user,
    )

    if is_neon_enabled():
        _sqlite_init_db = init_db

        def init_db():
            _sqlite_init_db()
            init_pg_schema()

        register_user = pg_register_user
        authenticate_user = pg_authenticate_user
        get_user_by_id = pg_get_user_by_id
        get_or_create_user = pg_get_or_create_user
        get_all_plans = pg_get_all_plans
        get_user_entitlement = pg_get_user_entitlement
        record_user_usage = pg_record_user_usage
        create_pending_payment = pg_create_pending_payment
        verify_and_activate_payment = pg_verify_and_activate_payment
        upgrade_user_subscription = pg_upgrade_user_subscription
        record_webhook_event = pg_record_webhook_event
        get_active_quota_warning = pg_get_active_quota_warning
        clear_quota_warning = pg_clear_quota_warning
        dismiss_quota_warning = pg_clear_quota_warning
        delete_user = pg_delete_user
        logger.info("Neon Lakebase Postgres enabled for Cloud SaaS tables (users, plans, subscriptions, payments, usage).")
except Exception as _neon_err:
    logger.warning(f"Neon Postgres adapter not active, using local SQLite fallback: {_neon_err}")





