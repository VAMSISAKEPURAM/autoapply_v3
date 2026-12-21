"""
Architecture & End-to-End Integration Verification Tests
Tests that Frontend, Backend, Agent, and Shared layers work cleanly together.
"""
import unittest
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database.db import get_summary_stats, get_db_connection
from shared.constants.platforms import SUPPORTED_PLATFORMS, JOB_STATUS_LIFECYCLE
from shared.contracts.agent_protocol import AgentRunRequest, AgentRunResponse
from agent.job_discovery.platforms import get_all_registered_platforms
from agent.resume_parser.parser import parse_resume_content
from agent.job_analysis.filters import filter_job


class TestCleanArchitecture(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        # Authenticate test client for protected API checks
        import time
        email = f"arch_test_{int(time.time() * 1000)}@example.com"
        res = self.client.post("/api/auth/register", json={
            "name": "Arch Test",
            "email": email,
            "password": "Password123!",
            "plan": "free"
        })
        if res.status_code == 200 and res.json().get("token"):
            self.client.headers.update({"Authorization": f"Bearer {res.json()['token']}"})

    def test_shared_contracts(self):
        """Verify shared layer contracts and constants."""
        self.assertIn("naukri", SUPPORTED_PLATFORMS)
        self.assertIn("linkedin", SUPPORTED_PLATFORMS)
        self.assertIn("applied", JOB_STATUS_LIFECYCLE)

        req = AgentRunRequest(action="scrape", sites=["naukri"], dry_run=True)
        self.assertEqual(req.action, "scrape")
        self.assertEqual(req.sites, ["naukri"])
        self.assertTrue(req.dry_run)

    def test_backend_health_and_stats(self):
        """Verify backend API endpoints return valid 200 responses."""
        res_health = self.client.get("/health")
        self.assertEqual(res_health.status_code, 200)
        self.assertEqual(res_health.json().get("status"), "ok")

        res_stats = self.client.get("/api/stats")
        self.assertEqual(res_stats.status_code, 200)
        stats = res_stats.json()
        self.assertIn("total", stats)
        self.assertGreaterEqual(stats["total"], 0)

    def test_backend_jobs_pagination(self):
        """Verify backend /api/jobs endpoint handles pagination and filtering."""
        res_jobs = self.client.get("/api/jobs?page=1&page_size=5")
        self.assertEqual(res_jobs.status_code, 200)
        data = res_jobs.json()
        self.assertIn("jobs", data)
        self.assertIn("total", data)
        self.assertEqual(data["page"], 1)
        self.assertEqual(data["page_size"], 5)

    def test_backend_plans_and_platforms(self):
        """Verify catalog of plans and platform adapter telemetry."""
        res_plans = self.client.get("/api/plans")
        self.assertEqual(res_plans.status_code, 200)
        plans = [p["id"] for p in res_plans.json().get("plans", [])]
        self.assertIn("free", plans)
        self.assertIn("pro", plans)

        res_plat = self.client.get("/api/platforms")
        self.assertEqual(res_plat.status_code, 200)
        plats_list = res_plat.json().get("platforms", [])
        plats = [p["code"] for p in plats_list]
        self.assertIn("naukri", plats)
        self.assertIn("linkedin", plats)
        self.assertIn("cutshort", plats)
        self.assertNotIn("shine", plats)
        for rp in ("wellfound", "himalayas", "turing", "uplers"):
            self.assertIn(rp, plats)
        remote_codes = [p["code"] for p in plats_list if p.get("isRemote") or p.get("category") == "remote"]
        self.assertEqual(remote_codes, ["wellfound", "himalayas", "turing", "uplers"])

    def test_agent_modular_adapters(self):
        """Verify agent platforms are registered and discoverable."""
        adapters = get_all_registered_platforms()
        self.assertIn("naukri", adapters)
        self.assertIn("linkedin", adapters)
        self.assertIn("indeed", adapters)
        self.assertIn("cutshort", adapters)
        self.assertNotIn("shine", adapters)
        self.assertIn("foundit", adapters)
        self.assertIn("instahyre", adapters)
        self.assertIn("wellfound", adapters)
        self.assertIn("himalayas", adapters)
        self.assertIn("turing", adapters)
        self.assertIn("uplers", adapters)

    def test_agent_resume_and_filter(self):
        """Verify agent parsing and job filtering logic."""
        resume_text = "Senior Python Developer with 5 years experience in Django, FastAPI, React, and AWS."
        parsed = parse_resume_content(resume_text)
        self.assertIn("text", parsed)
        self.assertGreater(len(parsed["text"]), 10)

        # Test job filter
        job = {
            "title": "Senior GenAI Engineer",
            "company": "Tech Corp",
            "location": "Bengaluru",
            "experience": "2-4 Yrs",
            "skills": "Python, Django, FastAPI"
        }
        passed, reason = filter_job(job)
        self.assertTrue(passed)

    def test_storage_database_integrity(self):
        """Verify database tables and connectivity."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM jobs")
            count = cursor.fetchone()[0]
            self.assertGreaterEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
