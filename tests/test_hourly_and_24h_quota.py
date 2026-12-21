"""Verify 1-hour scheduler interval and rolling 24-hour Free plan quota (10 jobs / 24h)."""
import sqlite3
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from backend.app.database import db
from agent.workflows import scheduler


def test_scheduler_runs_every_1_hour_for_free_plan(monkeypatch):
    """Both Free and Pro plans must schedule every 1 hour."""
    monkeypatch.setattr(
        db,
        "get_user_entitlement",
        lambda user_id=1: {"isPro": False, "planId": "free", "dailyLimit": 10},
    )
    called_intervals = []

    class _FakeScheduleJob:
        def do(self, fn):
            return self

    class _FakeHours:
        def do(self, fn):
            return self

    def _fake_every(n=1):
        called_intervals.append(n)
        return type("_E", (), {"hours": _FakeHours()})()

    monkeypatch.setattr(scheduler.schedule, "every", _fake_every)
    monkeypatch.setattr(scheduler.schedule, "clear", lambda: None)
    monkeypatch.setattr(scheduler.schedule, "run_pending", lambda: None)
    monkeypatch.setattr(scheduler, "run_hourly_job_cycle", lambda: None)

    with scheduler._scheduler_lock:
        scheduler.scheduler_state["is_running"] = False

    started = scheduler.start_background_scheduler()
    assert started is True
    status = scheduler.get_scheduler_status()
    assert status["intervalHours"] == 1
    scheduler.stop_background_scheduler()


def _use_sqlite_db(tmp_path, monkeypatch, filename):
    import importlib
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("DATABASE_URL_UNPOOLED", "")
    import backend.app.database.neon_pg as neon_pg
    importlib.reload(neon_pg)
    importlib.reload(db)
    test_db = tmp_path / filename
    monkeypatch.setattr(db, "DB_PATH", test_db)
    db.init_db()
    return test_db


def test_free_plan_quota_10_per_24h_rolling_reset(tmp_path, monkeypatch):
    """Free plan allows 10 jobs in 24h, blocks 11th, and resets after 24h."""
    test_db = _use_sqlite_db(tmp_path, monkeypatch, "test_quota_24h.db")

    user = db.get_or_create_dev_user()
    uid = user["id"]

    # Record 10 applications right now
    for i in range(10):
        db.record_user_usage(user_id=uid, job_id=None, platform="naukri", status="applied")

    ent = db.get_user_entitlement(uid)
    assert ent["usedToday"] == 10
    assert ent["remainingToday"] == 0
    assert ent["isQuotaExceeded"] is True

    allowed, _, _ = db.check_user_daily_quota(uid)
    assert allowed is False

    # Age those 10 records back by 25 hours -> quota must reset to 0 used / 10 remaining!
    old_ts = (datetime.now(timezone.utc) - timedelta(hours=25)).strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(test_db) as conn:
        conn.execute("UPDATE usage_records SET attempted_at = ?", (old_ts,))
        conn.commit()

    ent_after = db.get_user_entitlement(uid)
    assert ent_after["usedToday"] == 0
    assert ent_after["remainingToday"] == 10
    assert ent_after["isQuotaExceeded"] is False

    allowed_after, _, _ = db.check_user_daily_quota(uid)
    assert allowed_after is True


def test_legacy_subscription_resets_after_24_hours(tmp_path, monkeypatch):
    """Legacy subscription Free Trial row must also reset after 24h, not stay at 10 forever."""
    test_db = _use_sqlite_db(tmp_path, monkeypatch, "test_legacy_24h.db")

    for _ in range(10):
        db.increment_application_usage()

    allowed_now, _, info_now = db.check_quota_available()
    assert allowed_now is False
    assert info_now["applicationsUsed"] == 10

    # Backdate cycle_start_date by 25 hours
    old_ts = (datetime.now(timezone.utc) - timedelta(hours=25)).strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(test_db) as conn:
        conn.execute("UPDATE subscription SET cycle_start_date = ?, cycle_end_date = NULL WHERE id = 1", (old_ts,))
        conn.commit()

    allowed_later, _, info_later = db.check_quota_available()
    assert allowed_later is True
    assert info_later["applicationsUsed"] == 0
    assert info_later["applicationsRemaining"] == 10
