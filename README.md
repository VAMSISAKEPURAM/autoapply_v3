# 🚀 AutoApply AI - Modular 3-Tier Autonomous Job Application Suite

An enterprise-grade, anti-bot-aware autonomous job discovery, fit ranking, and application system organized into a clean, decoupled 3-tier architecture: **Frontend UI**, **Backend REST API**, and **AI Autonomous Agent**.

Supports **6 major hiring platforms**:
- **Naukri.com**
- **LinkedIn** (Easy Apply)
- **Foundit** (Monster India)
- **Indeed** (India)
- **Shine.com**
- **Instahyre**

---

## 🏛️ Clean 3-Tier System Architecture

```text
AI-Job-Application-Agent/
│
├── frontend/                          # Client-Side User Interface & Tracking Dashboard
│   ├── public/                        # Static web assets served to browser
│   │   ├── css/                       # Theme and glassmorphic styling
│   │   ├── js/                        # Client-side reactivity & Razorpay integration
│   │   ├── index.html                 # Main application dashboard
│   │   ├── landing.html               # Subscription plans landing page
│   │   └── checkout.html              # Pro plan checkout & UPI payment page
│   ├── src/                           # Modular UI component & service source
│   │   ├── components/                # Dashboard and landing view components
│   │   ├── services/                  # api.js API client wrapping Backend endpoints
│   │   └── styles/                    # Core stylesheets
│   ├── package.json                   # Frontend tooling configuration
│   └── README.md
│
├── backend/                           # FastAPI REST API & Central Communication Gateway
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes/                # Modular API route controllers
│   │   │   │   ├── agent.py           # Trigger & monitor autonomous execution
│   │   │   │   ├── auth.py            # Local session profile & authentication
│   │   │   │   ├── config.py          # User settings & credentials management
│   │   │   │   ├── jobs.py            # Paginated job tracking & Excel export
│   │   │   │   ├── payment.py         # Razorpay orders & entitlement verification
│   │   │   │   ├── platforms.py       # Session status & interactive logins
│   │   │   │   └── scheduler.py       # Background daemon scheduling controls
│   │   │   └── dependencies/          # Dependency injection (Auth, DB)
│   │   ├── core/                      # Environment, security, & logging configuration
│   │   ├── database/                  # SQLite connection pooling & schema migrations
│   │   ├── models/                    # Pydantic schemas & response models
│   │   ├── services/                  # Business logic isolating API routes from data
│   │   └── main.py                    # ASGI server entrypoint
│   ├── requirements.txt               # Backend Python dependencies
│   └── README.md
│
├── agent/                             # Autonomous AI Engine & Browser Automation
│   ├── job_discovery/                 # Search query builders & platform scrapers
│   │   └── platforms/                 # Platform adapters (Naukri, LinkedIn, Indeed, etc.)
│   ├── job_analysis/                  # Experience, location & target domain filters
│   ├── resume_parser/                 # Multi-format resume parser (PDF, DOCX, TXT)
│   ├── resume_matching/               # Groq LLM fit scoring & screening question solver
│   ├── application/                   # Stealth Playwright form-filler & submission engine
│   ├── browser_automation/            # Anti-detection stealth routines & sessions
│   ├── workflows/                     # 24/7 background scheduler daemon
│   ├── tools/                         # Licensing, telemetry & Excel exporters
│   ├── memory/                        # Execution state & database persistence
│   ├── config/                        # Search terms, filters & platform config
│   ├── utils/                         # Anti-detection jitter, loggers & helpers
│   ├── main.py                        # Standalone CLI orchestration entrypoint
│   ├── requirements.txt               # AI Agent Python dependencies
│   └── README.md
│
├── shared/                            # Layer Contracts, Types & Cross-Cutting Constants
│   ├── constants/                     # Platform codes, job lifecycles, default models
│   ├── contracts/                     # Agent-Backend REST API contract schemas
│   └── types/                         # Shared data structures and records
│
├── storage/                           # Centralized Persistent Data & Storage
│   ├── data/                          # SQLite agent.db & platform session JSON states
│   ├── resumes/                       # Raw candidate resumes (resume.txt, PDFs)
│   ├── reports/                       # Generated Excel workbooks
│   ├── screenshots/                   # Playwright application audit captures
│   └── logs/                          # Rotating date-stamped execution logs
│
├── scripts/                           # 1-Click Startup & Lifecycle Scripts (Batch & PS)
│   ├── start_all.bat                  # Launch complete suite (Backend + Frontend browser)
│   ├── start_backend.bat              # Start FastAPI REST API server on port 8000
│   ├── start_frontend.bat             # Open Dashboard UI in default browser
│   ├── start_agent.bat                # Run autonomous agent CLI cycle directly
│   ├── start_all.ps1                  # PowerShell launcher for complete suite
│   ├── start_backend.ps1              # PowerShell backend launcher
│   ├── start_frontend.ps1             # PowerShell frontend launcher
│   └── start_agent.ps1                # PowerShell agent runner
│
├── tests/                             # Comprehensive Integration & Unit Test Suite
│   ├── test_architecture.py           # 3-tier layer isolation & contract verification
│   └── test_agent.py                  # Scraping, scoring, and deduplication tests
│
├── dist/                              # Standalone Windows software installer build
├── .env.example                       # Environment configuration template
├── .gitignore                         # Git exclusion rules protecting local credentials
└── requirements.txt                   # Root dependency manifest
```

---

## 🔄 Communication Flow & Decoupled Architecture

```
┌─────────────────────────────────┐
│     Frontend UI (Port 3000/8000)│
│  - Dashboard & Analytics View   │
│  - Settings & Profile Editor    │
│  - One-Click Execution Controls │
└──────────────┬──────────────────┘
               │ HTTP REST API (`/api/*`)
               ▼
┌─────────────────────────────────┐
│  Backend API Gateway (Port 8000)│
│  - FastAPI REST Routing         │
│  - SQLite Database Operations   │
│  - Subscription Entitlements    │
└──────────────┬──────────────────┘
               │ IPC / Process Invocation / Service Bridge
               ▼
┌─────────────────────────────────┐
│       AI Autonomous Agent       │
│  - Job Discovery (6 Platforms)  │
│  - Groq LLM Resume Fit Scoring  │
│  - Playwright Anti-Bot Stealth  │
│  - Atomic Excel Tracker Exporter│
└──────────────┬──────────────────┘
               │ Stealth Automation Sessions
               ▼
┌─────────────────────────────────┐
│   External Hiring Platforms     │
│  (Naukri, LinkedIn, Indeed, etc)│
└─────────────────────────────────┘
```

---

## ⚡ Quick Start & Local Execution

### 1. Prerequisites
- Python 3.10+ (Python 3.13 tested)
- Google Chrome or Chromium (for Playwright browser automation)
- A free **Groq Cloud API Key** for LLM fit ranking

### 2. Environment Configuration
Copy `.env.example` to `.env` and insert your Groq API key:
```bash
cp .env.example .env
```
Edit `.env`:
```ini
GROQ_API_KEY=gsk_your_groq_api_key_here
```

### 3. One-Click Launch (Complete Suite)
Double-click `scripts/start_all.bat` or run in terminal:
```cmd
scripts\start_all.bat
```
This automatically:
1. Activates your Python virtual environment.
2. Initializes SQLite tables and migrations in `storage/data/agent.db`.
3. Starts the FastAPI backend REST API server on `http://127.0.0.1:8000`.
4. Opens the AutoApply AI Dashboard in your default browser at `http://127.0.0.1:8000/`.

---

## 🛠️ Individual Service Management

### Starting Backend API
```cmd
scripts\start_backend.bat
```
- Interactive API Docs (Swagger): `http://127.0.0.1:8000/docs`
- Alternative API Docs (ReDoc): `http://127.0.0.1:8000/redoc`

### Starting Frontend
```cmd
scripts\start_frontend.bat
```

### Running the AI Agent via CLI
You can run autonomous agent workflows directly from the CLI:
```cmd
# Run complete autonomous loop (Scrape -> LLM Rank -> Apply)
scripts\start_agent.bat run

# Scrape jobs from specific platforms
python -m agent.main scrape --sites naukri,linkedin

# Score pending unscored jobs with Groq LLM
python -m agent.main rank

# Apply to qualified matched jobs
python -m agent.main apply

# Interactive authentication login
python -m agent.main login --site linkedin

# View database application metrics summary
python -m agent.main summary

# Export tracked jobs to Excel workbook
python -m agent.main export
```

---

## 🧪 Testing and Verification

Run the full automated test suite verifying all 3 layers, contracts, and database integrity:
```bash
# Architecture and layer integration tests
.\venv\Scripts\python.exe -m unittest tests/test_architecture.py -v

# Core agent scraping, filtering, and scoring tests
.\venv\Scripts\python.exe -m unittest tests/test_agent.py -v
```

All 20 tests pass with zero errors.
