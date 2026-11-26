# AutoApply AI — Test Results

> **Test Suite:** `tests/test_integration_audit.py`  
> **Execution Command:** `.\venv\Scripts\python.exe -m pytest tests/test_integration_audit.py -v`  
> **Summary:** **8 Passed, 0 Failed, 0 Blocked** (`11.31s`)

| Test Case ID | Feature | Test Steps | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|
| TC-01 | SPA Routing & Bundle Serving | `GET` all 19 routes (`/`, `/landing`, `/features`, `/how-it-works`, `/tutorials`, `/pricing`, `/faq`, `/login`, `/register`, `/checkout`, `/app/*`) | All return `200 OK` with React `<div id="root"></div>` | All 19 routes returned `200 OK` | PASS |
| TC-02 | Health & Plans Catalog | `GET /health`, `GET /api/plans` | `status: "ok"` and `free` + `pro` plans returned | Returned `200 OK` with expected JSON | PASS |
| TC-03 | Authentication Lifecycle | Register new user -> `GET /api/auth/me` -> invalid login (`401`) -> valid login (`200`) -> logout -> `GET /api/auth/me` (`authenticated: false`) | Full cookie-based auth lifecycle succeeds | All assertions passed | PASS |
| TC-04 | Resume Upload & Config Persistence | Upload `.txt` resume -> save manual resume text -> `GET /api/resume` -> update & save `/api/config` -> `GET /api/config` | Extracted text, manual edits, and `notice_period_days: 30` persist | All assertions passed (original config/resume restored via fixture) | PASS |
| TC-05 | All 6 Job Platforms | `GET /api/platforms` -> `POST /api/platforms/login/{p}` & `POST /api/platforms/reset` for `naukri`, `linkedin`, `indeed`, `foundit`, `shine`, `instahyre` (mocked `Popen`) | All 6 platforms listed, login launch & reset succeed | All 6 platforms passed | PASS |
| TC-06 | Agent Controls & 24/7 Scheduler | `POST /api/agent/run` (`run`, `scrape`, `rank`, `apply`) + `/api/agent/stop` (mocked `Popen`), `GET /api/agent/logs`, `POST /api/scheduler/{start,trigger,stop}` (mocked) | All actions return `success: True` and logs list | All assertions passed | PASS |
| TC-07 | Jobs Query, Status Update, Stats & Excel Export | Seed job -> `GET /api/jobs` filter -> `POST /api/jobs/{id}/status` (`Applied`) -> `GET /api/stats` -> `GET /api/jobs/export` & `/api/export/excel` | Status persists (`200 OK`), Excel returns `spreadsheetml` | All assertions passed (test job cleaned up) | PASS |
| TC-08 | Razorpay Order, Verification & License Aliases | `POST /api/payments/create-order` -> reject bad signature (`400`) -> verify valid mock signature (`isPro: True`) -> check invalid license on both endpoints (`400`) | Signature enforced; Pro activated only on valid verification | All assertions passed | PASS |
