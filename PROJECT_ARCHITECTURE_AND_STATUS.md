# AutoApply AI - System Architecture, Operation & Current Status Handover

> **Document Version**: 2.1 (Production Local Release)  
> **Prepared For**: Technical AI Engineering Handover / Claude Enhancement  
> **Repository Root**: `d:\D_Drive\Job_search_apply_agent`  
> **Last Verified**: November 2026  

---

## 1. Executive Summary & Purpose

**AutoApply AI** is a local, privacy-first, autonomous job application agent built for Windows PCs. It automates the entire candidate recruitment funnel across Indian and international hiring portals:
1. **Job Discovery**: Stealth web scraping across **Naukri, LinkedIn, Indeed, Foundit, Shine, and Instahyre**.
2. **Neural Relevance Scoring**: Groq LLM (`llama-3.3-70b-versatile`) scores each unscored job (0–100) against the candidate's uploaded resume and filter criteria.
3. **Autonomous Application**: Playwright-powered stealth Chromium browsers open visibly on the candidate's desktop to complete application forms, answer screening questions, stage/submit applications, and log evidence.
4. **Local SaaS Web UI**: Modern glassmorphic web dashboard (port `8000`) for profile configuration, 1-click platform logins, live log streaming, subscription tier enforcement (Free vs Pro), and application analytics.
5. **No Cloud Dependency**: All database records, session cookies, resumes, and logs live locally on the candidate's PC.

---

## 2. Decoupled 3-Tier Architecture

The codebase is organized into three independent layers with strict boundary separation:

```text
Job_search_apply_agent/
│
├── frontend/                   # Client-Side User Interface
│   ├── public/
│   │   ├── index.html          # Main 4-Tab Candidate & Agent Dashboard
│   │   ├── landing.html        # Public SaaS Landing & Pricing Page
│   │   ├── checkout.html       # Razorpay Mock & Live Checkout Flow
│   │   ├── js/
│   │   │   ├── app.js          # Core UI Controller (Tabs, Modals, Polling, WebSocket/Logs)
│   │   │   └── landing.js      # Landing Page & Auth Modal Controller
│   │   └── css/
│   │       ├── style.css       # Design System (Dark Glassmorphism, Responsive Grid)
│   │       └── landing.css     # Landing Page Styles
│   └── README.md
│
├── backend/                    # Central REST API & Business Logic Layer
│   ├── app/
│   │   ├── main.py             # FastAPI App Entrypoint & Static Files Mounting
│   │   ├── core/               # App Configuration, Logging, PBKDF2/JWT Security
│   │   ├── database/           # SQLite ORM & Schema Engine (agent.db)
│   │   ├── api/
│   │   │   ├── dependencies/   # Auth Cookie & JWT Token Validation
│   │   │   └── routes/         # auth, config, agent, platforms, jobs, payment, scheduler
│   │   └── services/           # agent_service, platform_service, config_service, payment_service
│   └── README.md
│
├── agent/                      # Autonomous AI & Browser Automation Engine
│   ├── main.py                 # CLI & Automation Orchestrator (run, scrape, rank, apply, login)
│   ├── browser_automation/     # Stealth Playwright Contexts, Anti-Bot Scripts, Auth Sessions
│   ├── job_discovery/          # Multi-Platform Web Scrapers (Naukri, LinkedIn, Indeed, etc.)
│   ├── resume_matching/        # Groq LLM Semantic Fit Evaluator & Prompt Templates
│   ├── resume_parser/          # PDF/DOCX/TXT Neural Text Extractor & Heuristics
│   ├── application/            # Form Fillers, Screening Question Handlers, Application Submissions
│   ├── platforms/              # Abstract Base & Platform-Specific Adapters (Naukri, LinkedIn, etc.)
│   ├── workflows/              # 24/7 Master Agent Background Scheduler Daemon
│   ├── config/                 # settings.yaml (Candidate & Search Preferences), resume.txt
│   └── tools/                  # Excel Exporter, License Validation
│
├── storage/                    # Persistent Local Data Storage
│   ├── data/
│   │   ├── agent.db            # SQLite Database (Jobs, Users, Subscriptions, History)
│   │   ├── active_user.json    # Active Session Token & Entitlements
│   │   └── sessions/           # Human Browser Session Cookies (*.json)
│   ├── resumes/                # Uploaded Original Resumes (PDF, DOCX) & Plain Text
│   ├── reports/                # Exported Application Tracking Spreadsheets (job_applications.xlsx)
│   ├── logs/                   # Centralized Execution Logs (agent.log)
│   └── screenshots/            # Visual Application Proof & Staged Forms
│
├── dist/                       # Standalone Windows Executable Distribution
│   └── AutoApplyAI/            # PyInstaller Portable Application (No Python needed on target PC)
│
├── run_agent.bat               # 1-Click Windows Launcher (Boots server + opens browser)
├── start_applying.bat          # 1-Click Direct Application Launcher
├── .env                        # Local Secrets (GROQ_API_KEY, RAZORPAY_KEY_ID, SECRET_KEY)
└── requirements.txt            # Python Dependencies
```

---

## 3. End-to-End Execution Flow

### Step 0: Bootstrapping via Launcher (`run_agent.bat`)
1. User double-clicks `run_agent.bat`.
2. Script verifies local virtualenv `venv\Scripts\python.exe`.
3. Checks if backend server is listening on port `8000`:
   - If not running, launches `uvicorn backend.app.main:app --host 127.0.0.1 --port 8000` minimized in background.
   - Pings loopback for 3 seconds to guarantee readiness.
4. Checks `storage\data\active_user.json`:
   - **If first-time user (unauthenticated)**: Launches `http://127.0.0.1:8000/landing`.
   - **If existing user (authenticated)**: Launches `http://127.0.0.1:8000/` (Main Dashboard).
5. CMD launcher stays open with interactive options (`[1] Open Dashboard`, `[2] Landing`, `[3] CLI Run`, `[Q] Quit`).

### Step 1: Authentication & Onboarding
* User registers/logs in via modal on `/landing` or `/`.
* `POST /api/auth/login` or `POST /api/auth/register` validates credentials against `agent.db` (`users` table).
* Passwords are encrypted using **PBKDF2 with SHA-256** (100,000 salt iterations).
* Session token (JWT) is saved in `storage/data/active_user.json` and issued as an HTTP-only browser cookie.
* User is redirected to the **Main Dashboard (`/`)** on **Tab 1: Profile & Resume**.

### Step 2: Tab 1 — Candidate Profile & Neural Resume Parsing
1. Candidate drags & drops resume file (PDF, DOCX, TXT) into the dropzone.
2. Frontend sends `multipart/form-data` to `POST /api/resume/upload`.
3. Backend `parse_and_save_uploaded_resume()`:
   - Saves original binary to `storage/resumes/<filename>`.
   - Extracts plain text using `pypdf.PdfReader`, docx XML parser, or UTF-8 decoder.
   - Saves extracted text to `agent/config/resume.txt` and `storage/resumes/resume.txt`.
   - Runs heuristic metadata extraction: detects candidate name, email, phone, experience years, skills list, target roles, and preferred locations.
   - Updates `agent/config/settings.yaml` candidate block automatically.
   - Returns `{ "success": true, "text": "...", "metadata": { ... } }`.
4. Web UI populates `#resumeTextArea` and candidate detail inputs in real time.
5. Candidate clicks **"Save & Continue to Step 2 ➔"**, which calls `POST /api/config` and transitions to Tab 2.

### Step 3: Tab 2 — Platform Connectivity Switchboard
1. Displays status cards for all 6 supported platforms (Naukri, LinkedIn, Indeed, Shine, Foundit, Instahyre).
2. Status is determined by existence and byte size of `storage/data/sessions/<platform>.json`.
3. For any unauthenticated portal, user clicks **"🔑 Launch Login"**:
   - Triggers `POST /api/platforms/login/<platform>`.
   - Launches a **visible Chromium browser window** on the user's screen.
   - User solves their OTP, 2FA, or CAPTCHA manually.
   - Playwright saves authenticated `storage_state` (cookies and local storage) to `storage/data/sessions/<platform>.json`.
   - Platform card status updates to **"Connected (XX KB)"**.
4. User adjusts Groq LLM model and Minimum Fit Score threshold ($\ge 75$) if desired.
5. Candidate clicks **"Continue to Step 3: Run Agent ➔"** (saves preferences and switches to Tab 3).

### Step 4: Tab 3 — Control Deck & Autonomous Execution
1. Candidate clicks **"Run Full Agent"** (or "Start Auto-Applying Now"):
   - Frontend calls `POST /api/agent/run` with `{ action: "run", dry_run: false }`.
   - Backend `start_agent_run()` spawns background subprocess:
     `python.exe -u -m agent.main run` (unbuffered output).
2. **Phase 1: Multi-Platform Discovery (`cmd_scrape`)**:
   - Opens browser in stealth mode.
   - Searches each enabled portal using candidate keywords and locations from `settings.yaml`.
   - Filters out duplicates and domain mismatches; upserts newly found job records into `agent.db` as `status="scraped"`.
3. **Phase 2: Groq LLM Relevance Fit Scoring (`cmd_rank`)**:
   - Queries unscored jobs from `agent.db`.
   - Passes job description, candidate `resume.txt`, and constraints to Groq API (`llama-3.3-70b-versatile`).
   - Receives JSON payload with fit score ($0 - 100$), pros, cons, and recommendations.
   - Updates `agent.db` with `relevance_score` and status `scored` (or `skipped` if below threshold).
4. **Phase 3: Autonomous Browser Apply (`cmd_apply`)**:
   - Queries jobs where `status='scored'` and `relevance_score >= min_score`.
   - Loops through platforms **one by one**:
     - Launches **visible Chrome browser window** on candidate's screen.
     - Navigates to job application URL.
     - Handles screening questions, checkboxes, salary inputs, and file upload prompts using candidate profile data.
     - Submits or stages the application.
     - Updates `agent.db` with status (`applied`, `external redirect`, `already applied`, or `failed`).
     - Appends entry into Excel spreadsheet [`storage/reports/job_applications.xlsx`](file:///d:/D_Drive/Job_search_apply_agent/storage/reports/job_applications.xlsx).
5. **Phase 4: Real-Time UI Synchronization**:
   - Web dashboard polls `GET /api/agent/logs?lines=120` every 2.5 seconds to stream live logs in the console terminal.
   - Polling `GET /api/stats` and `GET /api/jobs` keeps counters and application tables live.

---

## 4. Current Operational Status & Metrics

### Database Statistics (`storage/data/agent.db`)
* **Total Tracked Jobs**: `1,335`
* **Successfully Applied**: `265`
* **External Company Redirects**: `82`
* **Qualified & Scored (Awaiting Apply)**: `124`
* **Newly Scraped (Awaiting Scoring)**: `122`
* **Skipped (Below Threshold / Filter Mismatch)**: `655`
* **Failed / Error Forms**: `87`

### Active Candidate Session
* **Active User**: `vamsidatascientist7@gmail.com`
* **Candidate Name**: `SAKEPURAM VAMSI`
* **Default Password**: `Password123!`
* **Experience**: `2.9 Years`
* **Target Roles**: `Data Scientist`, `GenAI Engineer`, `Machine Learning Engineer`, `AI Engineer`
* **Locations**: `Remote`, `Bengaluru`, `Hyderabad`
* **Candidate Settings**: [`agent/config/settings.yaml`](file:///d:/D_Drive/Job_search_apply_agent/agent/config/settings.yaml)

### Platform Connection State (`storage/data/sessions/`)
| Platform | Status | Session Cookie Path | Size |
|---|---|---|---|
| **Naukri.com** | ✅ **Connected** | `storage/data/sessions/naukri.json` | 25.2 KB |
| **LinkedIn** | ✅ **Connected** | `storage/data/sessions/linkedin.json` | 7.3 KB |
| **Indeed** | ⏳ Needs 1-Click Login | `storage/data/sessions/indeed.json` | 0 KB |
| **Shine.com** | ⏳ Needs 1-Click Login | `storage/data/sessions/shine.json` | 0 KB |
| **Foundit** | ⏳ Needs 1-Click Login | `storage/data/sessions/foundit.json` | 0 KB |
| **Instahyre** | ⏳ Needs 1-Click Login | `storage/data/sessions/instahyre.json` | 0 KB |

---

## 5. Summary of Recent Architectural Fixes

1. **JavaScript Syntax Bug in `app.js` (Line 2898)**:
   - Resolved orphaned closing braces in `updateSubscriptionUI` that prevented browser evaluation of `app.js`.
   - Verified 100% clean syntax with `node --check frontend/public/js/app.js`.
2. **Dashboard Navbar Premium & Sign Out Buttons**:
   - Fixed `window.logoutUser()` to clear `active_user.json` and redirect to `/landing`.
   - Fixed `#btnNavbarUpgradePro` visibility so both Free and Pro users have accessible upgrade / management modals.
3. **Automatic Resume Text Extraction**:
   - Fixed parameter mismatch in `parse_and_save_uploaded_resume()` in `backend/app/services/config_service.py`.
   - Extracted text now automatically writes to `agent/config/resume.txt` and `storage/resumes/resume.txt`, updating the frontend editor and auto-populating candidate skills.
4. **Visible Multi-Platform Browser Automation**:
   - Updated `agent/platforms/__init__.py` `get_enabled_platforms()` to auto-detect and sequentially loop across all platforms with saved sessions.
   - Enforced visible browser window launching (`headless=False`) during application flow.
   - Added `-u` unbuffered flag to subprocess execution in `backend/app/services/agent_service.py` to enable live streaming of agent logs.
5. **Scheduler Workflow Import**:
   - Corrected relative import `from .main import ...` to `from agent.main import ...` in `agent/workflows/scheduler.py`.

---

## 6. Complete API Endpoint Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Serves main 4-tab application dashboard (`frontend/public/index.html`) |
| `GET` | `/landing` | Serves SaaS plans, pricing, and product showcase (`frontend/public/landing.html`) |
| `GET` | `/checkout` | Serves Razorpay mock/live payment page (`frontend/public/checkout.html`) |
| `POST` | `/api/auth/register` | Creates new candidate account, hashes password, saves session |
| `POST` | `/api/auth/login` | Authenticates candidate, generates JWT, writes `active_user.json` |
| `GET` | `/api/auth/me` | Returns current authentication state and entitlement details |
| `POST` | `/api/auth/logout` | Clears local active session and invalidates cookie |
| `GET` | `/api/config` | Retrieves candidate search preferences from `settings.yaml` |
| `POST` | `/api/config` | Updates search preferences and candidate info in `settings.yaml` |
| `GET` | `/api/resume` | Retrieves current plain text resume from `resume.txt` |
| `POST` | `/api/resume` | Updates plain text resume directly |
| `POST` | `/api/resume/upload` | Uploads binary resume (PDF/DOCX/TXT), parses text and heuristics |
| `GET` | `/api/platforms` | Lists all 6 job portals with connectivity and session status |
| `POST` | `/api/platforms/login/{p}` | Launches visible browser for manual 1-click human login |
| `POST` | `/api/platforms/reset` | Clears saved session cookies for target platform |
| `GET` | `/api/status` | Returns engine state (`isRunning`, `pid`), platforms, and quota |
| `POST` | `/api/agent/run` | Triggers asynchronous background execution (`run`, `scrape`, `rank`, `apply`) |
| `POST` | `/api/agent/stop` | Halts currently running agent subprocess |
| `GET` | `/api/agent/logs` | Streams recent $N$ lines from `storage/logs/agent.log` |
| `GET` | `/api/jobs` | Paginated and filtered candidate job list from database |
| `GET` | `/api/stats` | High-level summary metrics (Applied, Scraped, Scored, Skipped) |
| `GET` | `/api/export/excel` | Generates and downloads real-time Excel application report |
| `GET` | `/api/subscription/status` | Returns active plan tier (`Free` vs `Pro`) and quota countdown |
| `POST` | `/api/payments/create-order` | Generates Razorpay checkout order |
| `POST` | `/api/payments/verify` | Verifies Razorpay payment signature and upgrades user to Pro |

---

## 7. Recommended Next Enhancements for Claude

When collaborating with Claude to enhance the application, here are the top high-impact opportunities:

1. **LLM-Tailored Resume Generation per Job**:
   - Currently, the agent uses a single master `resume.txt` to evaluate fit scores.
   - *Enhancement*: Before applying to an ultra-high match job ($\ge 85$), invoke Groq to produce a customized 1-page resume PDF tailored to the specific job description's keywords.
2. **Deep Scraper Pagination for Indeed & Foundit**:
   - Naukri and LinkedIn scraping are deep and robust. Indeed and Foundit adapters currently parse 1–2 pages.
   - *Enhancement*: Enhance infinite scroll and pagination selectors for Indeed and Foundit to match Naukri's yield.
3. **Automated Captcha Audio / Vision Solver**:
   - When interactive login encounters Cloudflare Turnstile or Recaptcha, a human currently solves it.
   - *Enhancement*: Add optional whisper-based audio captcha solving or 2Captcha API integration as an automated fallback.
4. **Desktop System Tray Notifications**:
   - Add a lightweight system tray icon using `pystray` to alert the candidate when an application has been submitted or an external redirect requires attention.
