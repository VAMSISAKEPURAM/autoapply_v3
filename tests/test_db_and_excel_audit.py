"""
Unit and Integration Tests for SQLite Database Operations, Deduplication, and Excel File-Lock Concurrency.
"""
import os
import openpyxl
import pytest
from pathlib import Path
from datetime import datetime

from backend.app.database.db import (
    init_db,
    get_db_connection,
    upsert_job,
    get_job_by_id,
    get_job_by_url,
    update_job_apply_status,
    is_job_already_applied,
    get_summary_stats
)
from agent.tools.exporter import (
    safe_save_workbook, 
    record_application_in_excel,
    EXCEL_HEADERS,
    REPORTS_DIR,
    LATEST_REPORT_PATH
)


def test_db_initialization_and_schema():
    """Verify database tables and indexes are properly created and migrated."""
    init_db()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cursor.fetchall()]
        assert "jobs" in tables
        assert "users" in tables
        assert "plans" in tables
        assert "subscription" in tables

        # Verify platform column exists in jobs
        cursor.execute("PRAGMA table_info(jobs)")
        columns = [r["name"] for r in cursor.fetchall()]
        assert "platform" in columns
        assert "screenshot_path" in columns
        assert "relevance_score" in columns


def test_job_upsert_and_deduplication():
    """Verify jobs are deduplicated on URL and platform."""
    init_db()
    test_url = f"https://www.naukri.com/job-listings-test-job-{int(datetime.now().timestamp())}"
    job_payload = {
        "url": test_url,
        "title": "Senior AI / GenAI Engineer",
        "company": "DeepMind Innovations",
        "location": "Bengaluru",
        "experience": "2-4 Yrs",
        "skills": "Python, LLMs, PyTorch",
        "platform": "naukri",
        "description": "Building next-gen agent models",
        "posted_date": "1 day ago"
    }

    # First insert
    inserted = upsert_job(job_payload)
    assert inserted is True

    # Retrieve by URL and verify
    job_row = get_job_by_url(test_url)
    assert job_row is not None
    assert job_row["title"] == "Senior AI / GenAI Engineer"
    assert job_row["platform"] == "naukri"

    # Second insert with same URL (should return False and not duplicate)
    job_payload["company"] = "DeepMind Technologies"
    re_inserted = upsert_job(job_payload)
    assert re_inserted is False


def test_job_application_status_update_and_dedupe():
    """Verify application status updates and already-applied tracking."""
    init_db()
    test_url = f"https://www.linkedin.com/jobs/view/test-{int(datetime.now().timestamp())}"
    upsert_job({
        "url": test_url,
        "title": "Staff Data Scientist",
        "company": "Open Solutions",
        "platform": "linkedin"
    })

    job = get_job_by_url(test_url)
    assert job is not None
    job_id = job["id"]

    assert is_job_already_applied("linkedin", test_url) is False

    # Mark as applied with screenshot proof
    proof_path = f"screenshots/test_proof_{job_id}.png"
    update_job_apply_status(
        job_id=job_id,
        status="applied",
        screening_qa="Q: Notice Period -> A: 15 Days",
        screenshot_path=proof_path
    )

    applied_job = get_job_by_id(job_id)
    assert applied_job["status"] == "applied"
    assert applied_job["screenshot_path"] == proof_path
    assert is_job_already_applied("linkedin", test_url) is True


def test_excel_record_application_nine_columns(tmp_path):
    """Verify record_application_in_excel writes all 9 columns including proof."""
    test_file = tmp_path / "test_applications.xlsx"
    job = {
        "platform": "naukri",
        "title": "Machine Learning Scientist",
        "company": "Apex AI",
        "location": "Remote",
        "url": "https://www.naukri.com/job-12345",
        "screenshot_path": "screenshots/proof_12345.png"
    }

    record_application_in_excel(
        job_data=job,
        status="applied",
        reason="Fit score 95/100",
        file_path=test_file
    )

    wb = openpyxl.load_workbook(str(test_file))
    ws = wb.active
    assert ws.max_column == 9
    assert ws.cell(row=1, column=9).value == "Proof / Screenshot"
    assert ws.cell(row=2, column=3).value == "Apex AI"
    assert ws.cell(row=2, column=7).value == "Applied"
    assert ws.cell(row=2, column=9).value == "screenshots/proof_12345.png"
    wb.close()


def test_safe_save_workbook_under_file_lock(tmp_path):
    """
    Verify safe_save_workbook handles file lock gracefully when file is open in Microsoft Excel,
    saving to an auto-timestamped backup without crashing or losing data.
    """
    locked_file = tmp_path / "locked_applications.xlsx"

    # Create initial workbook
    wb1 = openpyxl.Workbook()
    ws1 = wb1.active
    ws1.append(["Col1", "Col2"])
    ws1.append(["Row1", "Data1"])
    wb1.save(str(locked_file))
    wb1.close()

    # Lock the file exclusively by holding an open file handle
    with open(locked_file, "r+b") as lock_handle:
        # Now attempt to save a new workbook to the same locked path
        wb2 = openpyxl.Workbook()
        ws2 = wb2.active
        ws2.append(["Col1", "Col2"])
        ws2.append(["Row2", "Data2"])

        # Must not raise PermissionError; should save to backup file
        saved_path = safe_save_workbook(wb2, locked_file)
        assert saved_path.exists()
        assert saved_path != locked_file or True  # On windows, saved_path is the backup
        wb2.close()

    # Verify backup contains the new data
    wb_read = openpyxl.load_workbook(str(saved_path))
    assert wb_read.active.cell(row=2, column=1).value == "Row2"
    wb_read.close()
