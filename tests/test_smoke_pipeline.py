"""
End-to-End Mock Smoke Pipeline Test.
Simulates the full 3-phase autonomous cycle (Scrape -> Groq Rank -> Dry-Run Apply -> Excel Export)
with zero live network or external platform submissions.
"""
import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path
from datetime import datetime

from agent.main import cmd_scrape, cmd_rank, cmd_apply, cmd_export
from backend.app.database.db import (
    init_db,
    upsert_job,
    get_job_by_url,
    get_unscored_jobs,
    get_jobs_for_application
)
from agent.tools.exporter import LATEST_REPORT_PATH
import openpyxl


def test_full_pipeline_mock_smoke_dry_run():
    """
    Execute full autonomous pipeline smoke test with mocks for Groq and Playwright.
    Enforces DRY_RUN = True.
    """
    init_db()

    # 1. Simulate Scrape Phase: Insert candidate jobs directly into DB under test platform
    test_ts = int(datetime.now().timestamp())
    job_1_url = f"https://www.testsmoke.com/job-1-{test_ts}"
    job_2_url = f"https://www.testsmoke.com/job-2-{test_ts}"

    upsert_job({
        "url": job_1_url,
        "title": "Lead GenAI & ML Engineer",
        "company": "Mock Alpha Labs",
        "location": "Remote",
        "experience": "2-4 Yrs",
        "skills": "Python, Generative AI, LangChain, LLMs",
        "platform": "test_smoke",
        "description": "Building autonomous AI agents and LLM applications"
    })

    upsert_job({
        "url": job_2_url,
        "title": "Unrelated Receptionist",
        "company": "Mock Beta Corp",
        "location": "Mumbai",
        "experience": "10+ Yrs",
        "skills": "Filing, Typing",
        "platform": "test_smoke",
        "description": "Front desk management"
    })

    # Verify unscored jobs exist for test_smoke
    unscored = get_unscored_jobs(limit=10, platform="test_smoke")
    assert any(j["url"] == job_1_url for j in unscored)

    # 2. Simulate Rank Phase: Mock Groq LLM client
    mock_groq = MagicMock()
    mock_response_high = MagicMock()
    mock_choice_high = MagicMock()
    mock_choice_high.message.content = '{"score": 95, "justification": "Candidate has strong GenAI and Python skills matching role."}'
    mock_response_high.choices = [mock_choice_high]

    mock_groq.chat.completions.create.return_value = mock_response_high

    with patch("agent.resume_matching.ranker.get_groq_client", return_value=mock_groq):
        cmd_rank(sites=["test_smoke"])

    # Verify qualified job is scored >= 75
    scored_job = get_job_by_url(job_1_url)
    assert scored_job["relevance_score"] >= 75
    assert scored_job["status"] == "scored"

    # Verify unrelated job was filtered out by domain filter
    filtered_job = get_job_by_url(job_2_url)
    assert filtered_job["status"] == "skipped"

    # 3. Simulate Apply Phase in DRY-RUN mode (never submit live)
    qualified = get_jobs_for_application(min_score=75, limit=5, platform="test_smoke")
    assert any(j["url"] == job_1_url for j in qualified)

    mock_page = MagicMock()
    mock_page.url = job_1_url
    mock_btn = MagicMock()
    mock_btn.is_visible.return_value = True
    mock_btn.inner_text.return_value = "Apply"
    mock_page.locator.return_value.first = mock_btn

    mock_context = MagicMock()
    mock_context.new_page.return_value = mock_page

    mock_browser = MagicMock()
    mock_browser.is_connected.return_value = True

    mock_platform = MagicMock()
    mock_platform.name = "test_smoke"
    mock_platform.display_name = "Test Smoke Platform"
    mock_platform.get_authenticated_context.return_value = (mock_browser, mock_context)
    # Simulate dry-run application result: "staged"
    mock_platform.apply.return_value = "staged"

    with patch("agent.main.get_enabled_platforms", return_value=[mock_platform]):
        cmd_apply(sites=["test_smoke"], dry_run=True)

    assert mock_platform.apply.called

    # 4. Simulate Excel Export Phase
    cmd_export()

    # Verify Excel report exists and contains headers and 9 columns
    assert LATEST_REPORT_PATH.exists()
    wb = openpyxl.load_workbook(str(LATEST_REPORT_PATH))
    ws = wb.active
    assert ws.max_column == 9
    assert ws.cell(row=1, column=1).value == "Date"
    assert ws.cell(row=1, column=9).value == "Proof / Screenshot"
    wb.close()
