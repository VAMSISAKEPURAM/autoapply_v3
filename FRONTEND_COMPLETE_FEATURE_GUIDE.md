# AutoApply AI - Comprehensive Frontend & User Interface Architecture Guide

> **Version:** 2.0.0  
> **Target Audience:** Full-stack Engineers, Product Designers, Automation Testers, and End Users.  
> **Scope:** Exhaustive catalog of every visual component, input control, modal dialog, interactive workflow, and backend API integration from the initial launching page to the deepest checkout and dashboard screens.

---

## Table of Contents
1. [Architecture & Design System Overview](#1-architecture--design-system-overview)
2. [Page 1: Public Launching & Marketing Page (`/landing`)](#2-page-1-public-launching--marketing-page-landing)
   - [2.1 Global Landing Header & Navigation](#21-global-landing-header--navigation)
   - [2.2 Hero Section & Live Engine Simulation Mockup](#22-hero-section--live-engine-simulation-mockup)
   - [2.3 Core Features Showcase Grid](#23-core-features-showcase-grid)
   - [2.4 Interactive Workflow ("How It Works")](#24-interactive-workflow-how-it-works)
   - [2.5 Interactive Video & Step-by-Step Tutorials](#25-interactive-video--step-by-step-tutorials)
   - [2.6 Pricing Comparison Matrix (Free vs. Pro)](#26-pricing-comparison-matrix-free-vs-pro)
   - [2.7 Frequently Asked Questions (FAQ) Accordion](#27-frequently-asked-questions-faq-accordion)
   - [2.8 Global Footer & Security Architecture](#28-global-footer--security-architecture)
   - [2.9 Authentication Dialog Modal (Sign In & Sign Up)](#29-authentication-dialog-modal-sign-in--sign-up)
3. [Page 2: Main Application Dashboard (`/` or `/app`)](#3-page-2-main-application-dashboard--or-app)
   - [3.1 Top Navbar & Action Deck](#31-top-navbar--action-deck)
   - [3.2 3-Step Guided Onboarding Stepper Banner](#32-3-step-guided-onboarding-stepper-banner)
   - [3.3 Tab 1: Candidate Profile & Neural Resume Parser](#33-tab-1-candidate-profile--neural-resume-parser)
   - [3.4 Profile Review Modal (`profileReviewModal`)](#34-profile-review-modal-profilereviewmodal)
   - [3.5 Tab 2: Hiring Platforms Switchboard](#35-tab-2-hiring-platforms-switchboard)
   - [3.6 Tab 3: Automation Control Deck & Live Streaming Terminal](#36-tab-3-automation-control-deck--live-streaming-terminal)
   - [3.7 Tab 4: Job Discoveries & Application History Tracker](#37-tab-4-job-discoveries--application-history-tracker)
   - [3.8 Global Toast Notification System](#38-global-toast-notification-system)
4. [Page 3: Premium Monetization & Checkout Pages](#4-page-3-premium-monetization--checkout-pages)
   - [4.1 In-App Pro Upgrade Modal (`proUpgradeModal`)](#41-in-app-pro-upgrade-modal-proupgrademodal)
   - [4.2 Subscription & License Activation Modal (`subscriptionModal`)](#42-subscription--license-activation-modal-subscriptionmodal)
   - [4.3 Dedicated Pro Checkout Page (`/checkout`)](#43-dedicated-pro-checkout-page-checkout)
5. [Complete Frontend-to-Backend API Integration Matrix](#5-complete-frontend-to-backend-api-integration-matrix)

---

## 1. Architecture & Design System Overview

The AutoApply AI client interface is constructed as a high-performance, zero-latency Single Page Application (SPA) with dedicated multi-page routing handled by FastAPI. It requires zero heavy build toolchains (like Webpack or Vite) for end-user execution, running directly in any modern Chromium/Webkit/Firefox browser.

### Visual Design Tokens
* **Typography:** `Plus Jakarta Sans` (weights 400 through 800) for body, titles, and callouts; `JetBrains Mono` (weights 400, 500, 600) for console logs, code blocks, metrics, and technical values.
* **Color Palette (Dark Theme Modern Surface):**
  * Background Primary: `#0b0f19` (Deep Obsidian Void)
  * Elevated Surfaces: `#111827` / `#1e293b` (Slate Midnight)
  * Borders & Dividers: `rgba(255, 255, 255, 0.08)` to `rgba(99, 102, 241, 0.3)`
  * Brand Gradient: Linear 135deg Indigo (`#6366f1`) to Purple (`#a855f7`)
  * Accent Cyan: `#06b6d4` / `#38bdf8` (Scrape & Discoveries)
  * Accent Emerald: `#10b981` / `#22c55e` (Applied Status & Success)
  * Accent Amber: `#f59e0b` / `#fbbf24` (Warnings & Live Actions)
  * Accent Rose: `#ef4444` / `#f43f5e` (Errors & Termination)

---

## 2. Page 1: Public Launching & Marketing Page (`/landing`)

*Served via `frontend/public/landing.html` and powered by `frontend/public/js/landing.js`.*

The launching page serves as the public entrypoint for prospective users, returning candidates, and plan switchers. It provides interactive demonstrations, plan pricing comparisons, FAQ accordions, and integrated authentication.

```
+---------------------------------------------------------------------------------------------------+
|  [⚡ AutoApply AI]            Features   How It Works   Tutorials   Pricing   FAQ   [Sign In] [Start] |
+---------------------------------------------------------------------------------------------------+
|  (•) 6 Verified Platforms Supported • 10 Free Daily Applications                                  |
|                                                                                                   |
|  Autonomous AI Job Application Agent for Serious Candidates                                       |
|  Stop spending 3 hours daily copy-pasting resumes. Matches with Groq LLM & applies in stealth.    |
|                                                                                                   |
|  [🚀 Start Applying Free]     [▶ Watch Tutorial]                                                  |
|  ✓ Anti-Bot Emulation   ✓ Groq Neural Fit Scoring   ✓ Client Session Privacy   ✓ Excel Reports    |
|                                                                                                   |
|  +---------------------------------------------------------------------------------------------+  |
|  |  (•)(•)(•) autoapply.ai/app • Autonomous Execution Active                    [Live Engine]  |  |
|  |  [Active Platforms: Naukri, LinkedIn, Indeed...] | [Lead AI Engineer - 94% Fit Score]       |  |
|  |  [Bot QA: "Years of LLM experience?" -> "2.5 Yrs"] | [Console: Discovered 18 postings...]   |  |
|  +---------------------------------------------------------------------------------------------+  |
+---------------------------------------------------------------------------------------------------+
```

### 2.1 Global Landing Header & Navigation
* **Brand Logo & Title:** Interactive anchor (`/`) with a glowing thunderbolt icon (`⚡`) and the brand text "AutoApply AI Autonomous SaaS".
* **Anchor Navigation Links:**
  * `Features` -> Smooth-scrolls to `#features`.
  * `How It Works` -> Smooth-scrolls to `#how-it-works`.
  * `Tutorials` -> Smooth-scrolls to `#tutorials`.
  * `Pricing` -> Smooth-scrolls to `#pricing`.
  * `FAQ` -> Smooth-scrolls to `#faq`.
* **Action Buttons:**
  * **`Sign In` Button (`#navLoginBtn`):** Opens the Auth Modal in Sign-In mode.
  * **`Start Applying ➔` Button:** Checks current authentication state via `GET /api/auth/me`. If already logged in, redirects immediately to `/`; otherwise opens the Auth Modal in Sign-Up mode with the Free plan selected.

### 2.2 Hero Section & Live Engine Simulation Mockup
* **Status Pill Banner:** Displays live platform coverage: *"6 Verified Platforms Supported • 10 Free Daily Applications"*.
* **Main Headline:** High-impact typography emphasizing automated application efficiency.
* **CTA Button Group:**
  * `🚀 Start Applying Free` (`#heroStartBtn`): Launches the quick-start onboarding flow.
  * `▶ Watch Tutorial` (`#heroWatchBtn`): Smoothly scrolls down to the interactive video guides.
* **Trust Badges Row:** 4 verification checkmarks: Anti-Bot Human Emulation, Groq Neural Fit Scoring, 100% Client-Side Session Privacy, Instant Excel Audit Reports.
* **Interactive Live Simulation Window (`.hero-preview-window`):**
  * Simulated browser top bar with macOS-style traffic light dots and active URL `autoapply.ai/app`.
  * **Active Target Portals Badge Row:** Real-time visual pills for Naukri, LinkedIn, Indeed, Shine, Foundit, and Instahyre.
  * **Neural Fit Scoring Card:** Live mockup showing a "Lead AI / GenAI Engineer" role with a **94% Fit Score** and actual Groq LLM justification text.
  * **Autonomous Screening Bot Answer Box:** Demonstrates real-time question answering (e.g., question: *"How many years of experience do you have deploying fine-tuned LLMs?"* -> answer: *"2.5 Years"* extracted truthfully from candidate data).
  * **Simulated Terminal Console (`#heroConsoleLog`):** Rotates simulated real-time logs (`[ENGINE] Multi-portal scheduler active...`, `[SCRAPE] Found 18 new relevant postings...`, `[OK] LLM Fit Scorer evaluated: 14 qualified`).

### 2.3 Core Features Showcase Grid (`#features`)
Displays 6 cards highlighting genuine features implemented in the engine:
1. **6 Verified Platform Adapters:** Dedicated modules for Naukri, LinkedIn, Indeed, Foundit, Shine, and Instahyre with individual platform badge pills.
2. **Groq LLM Neural Fit Scoring:** Evaluation of resume text vs. job descriptions producing 0–100 integer scores with a configurable threshold (e.g., $\ge 75\%$).
3. **Autonomous Screening Questions QA:** Auto-answers recruiter screening modals (numbers, checkboxes, radio options, dropdowns, and free-text).
4. **Anti-Bot Stealth & Human Jitter:** Chromium stealth evasion, randomized mouse coordinates, natural keystroke jitter, and random delays.
5. **24/7 Master Agent Scheduler:** Continuous background daemon running automated hourly cycles.
6. **Screenshot Audit Trail & Excel Reports:** Timestamped PNG submission proof and automated Excel logging (`job_applications.xlsx`).

### 2.4 Interactive Workflow ("How It Works" `#how-it-works`)
5-step numbered card sequence explaining user progression:
1. *Step 1: Instant 1-Click Access* (Account creation & plan selection).
2. *Step 2: Sync Profile & Resume* (Drag & drop PDF/DOCX resume).
3. *Step 3: 1-Click Platform Login* (Launch visible browser for manual credentials/OTP).
4. *Step 4: Groq Relevance Scoring* (AI filters out irrelevant jobs).
5. *Step 5: Autonomous Apply & Proof* (Agent applies and records screenshot proof in Excel).

### 2.5 Interactive Video & Step-by-Step Tutorials (`#tutorials`)
* **Interactive Tab Switcher (`.tut-tab-btn`):**
  * `Overview & Setup`: Walkthrough on initial setup and resume parsing.
  * `Connecting Portals`: Demonstrates OTP handling and session saving.
  * `Running Automation`: Demonstrates dry-run preview vs. live application submission.
  * `Pro 24/7 Master Agent`: Shows background hourly daemon scheduling.
* **Interactive Video Mockup Container:** Simulated video player with play overlay, timeline progress bar, time counter (`04:15 / 07:30`), and video quality indicator (`1080p 60fps`).

### 2.6 Pricing Comparison Matrix (Free vs. Pro `#pricing`)
Presents side-by-side plan cards:
* **Free Plan Card (`₹0 / forever`):**
  * 10 job applications per day (replenishes daily at 00:00 IST).
  * All 6 job platforms enabled.
  * Groq LLM Resume Fit Scoring.
  * Autonomous recruiter screening Q&A.
  * Excel report generation.
  * CTA Button: `Get Started Free ➔` (`#btnSelectFree`) -> Opens signup with Free plan pre-selected.
* **Pro Access Card (`Featured / Recommended` - `₹1.00 Test Amount`):**
  * Unlimited applications per day (zero daily cap).
  * 24/7 Master Agent continuous hourly daemon.
  * Priority screening Q&A.
  * Verified Pro membership badge.
  * Verified payment receipt and audit history.
  * CTA Button: `⚡ Upgrade to Pro (₹1 Test) ➔` (`#btnSelectPro`) -> Opens signup with Pro plan pre-selected.

### 2.7 Frequently Asked Questions (FAQ) Accordion (`#faq`)
Interactive accordion with 6 expandable questions:
1. *Which job platforms are currently supported?*
2. *How does the AI answer employer screening questions?*
3. *How does the Free-tier daily limit work?*
4. *Why is the Pro tier priced at ₹1?* (Explains test verification status).
5. *Are my portal passwords stored on your servers?* (Explains zero-password-storage and local session token encryption).
6. *Can I cancel or get a refund?*

### 2.8 Global Footer & Security Architecture
* Brand summary, navigation columns (Product, Platforms, Legal & Privacy).
* Bottom security bar: *Zero Data Selling • Encrypted Session Tokens • IST Daily Reset*.

### 2.9 Authentication Dialog Modal (Sign In & Sign Up `#authModal`)
* **Modal Overlay:** Backdrop-blur dialog triggered from any "Sign In" or "Start Applying" button.
* **Selected Plan Badge (`#authPlanBadgeContainer`):** Dynamically updates to indicate the plan selected (`🆓 Free Plan` or `⚡ Pro Plan`).
* **Auth Mode Switcher Tabs:**
  * `Create Account` (`#tabBtnRegister`): Switches form to registration mode.
  * `Sign In` (`#tabBtnLogin`): Switches form to login mode.
* **Form Error Alert Box (`#authErrorAlert`):** Displays server-side validation or credential errors in red.
* **Input Fields:**
  * `Full Legal Name` (`#authFullName`): Shown only in registration mode.
  * `Email Address` (`#authEmail`): Validates email format.
  * `Password` (`#authPassword`): Enforces minimum 6 characters with masked input.
* **Submit Button (`#authSubmitBtn`):**
  * Calls `POST /api/auth/register` or `POST /api/auth/login`.
  * On success: stores HTTP-only cookie, clears previous session cookies and dashboard stats, and redirects to `/`.
* **Bottom Mode Toggle Link (`#authToggleBtn`):** In-place switch between "Already have an account? Sign In" and "Need an account? Create Account".

---

## 3. Page 2: Main Application Dashboard (`/` or `/app`)

*Served via `frontend/public/index.html` and powered by `frontend/public/js/app.js`.*

The Dashboard is the central control hub for authenticated candidates. It orchestrates the 3-step setup workflow, platform connections, automation engine, and application tracking.

```
+---------------------------------------------------------------------------------------------------+
| [⚡ AutoApply AI] [FREE PLAN] [10/10 Left] [Engine Ready] [Daemon: Idle] [475+ Jobs] | Nav Actions |
+---------------------------------------------------------------------------------------------------+
|  [ Step 1: Profile & Resume ]   ➔   [ Step 2: Connect Platforms ]   ➔   [ Step 3: Run Agent ]     |
+---------------------------------------------------------------------------------------------------+
|  [① Profile & Resume]       [② Platforms]       [③ Control Deck]       [④ Jobs Tracker]           |
+---------------------------------------------------------------------------------------------------+
|                                                                                                   |
|  ACTIVE TAB VIEW (Tab 1, Tab 2, Tab 3, or Tab 4)                                                  |
|                                                                                                   |
+---------------------------------------------------------------------------------------------------+
| [Toast Notification Stack Container (Fixed Bottom-Right)]                                         |
+---------------------------------------------------------------------------------------------------+
```

### 3.1 Top Navbar & Action Deck
* **Brand Identity:** Interactive logo (`⚡ AutoApply AI`).
* **Live System Metrics:**
  * **Plan Badge (`#navPlanBadge`):** Shows `FREE PLAN` or `PRO UNLIMITED`.
  * **Quota Text (`#navQuotaText`):** Shows daily applications remaining (e.g., `10/10 Left`).
  * **Engine Status Badge (`#engineStatusBadge`):** Shows `Engine Ready` or `Running` with a glowing green pulse dot (`#enginePulseDot`).
  * **Top Master Daemon Badge (`#topMasterDaemonBadge`):** Indicates 24/7 daemon status (`Daemon Idle` or `Active`).
  * **Total Jobs Tracked Badge (`#navTotalJobsCount`):** Shows total scraped jobs in SQLite database.
* **Action Buttons:**
  * `🌐 Public Landing`: Opens `/landing`.
  * `⚡ Upgrade to Pro (₹1)`: Opens `#proUpgradeModal`.
  * `💎 Plans & Quota`: Opens `#subscriptionModal`.
  * `📥 Download Excel`: Direct link to `GET /api/export/excel`.
  * `🚪 Sign Out` (`logoutUser()`): Calls `POST /api/auth/logout` and redirects to `/landing`.
  * `🚀 Run Full Pipeline`: Triggers full agent run directly from the header.

### 3.2 3-Step Guided Onboarding Stepper Banner
Visual 3-step sequence at the top of the dashboard:
* **Step 1 Indicator (`#stepIndicator1`):** Highlights active step. Clicking navigates to `tab-profile`.
* **Step 2 Indicator (`#stepIndicator2`):** Navigates to `tab-platforms`.
* **Step 3 Indicator (`#stepIndicator3`):** Navigates to `tab-control`.

---

### 3.3 Tab 1: Candidate Profile & Neural Resume Parser (`#tab-profile`)

A two-column workspace for resume ingestion and candidate preferences.

#### Column 1: Resume Upload & Neural Extraction
1. **Drag-and-Drop Dropzone (`#resumeDropzone`):**
   * Accepts `.pdf`, `.docx`, and `.txt`.
   * Drag-over visual highlight and real-time processing indicator (`Processing <file>...`).
   * Integrated with `POST /api/resume/upload`.
2. **Parsed Candidate Insights Card:**
   * Experience Pill (`#metaParsedExp`): Extracted years of experience.
   * Legal Name (`#metaParsedName`): Extracted name.
   * Executive Summary (`#metaParsedSummary`): Summarizes domain and candidate profile.
   * Skills Cloud (`#parsedSkillsCloud`): Rendered tag pills for all detected keywords.
3. **Plain-Text Resume Editor:**
   * Textarea (`#resumeTextArea`): Displays raw extracted text.
   * Button (`#saveResumeTextBtn`): Calls `POST /api/resume` to persist manual text changes.

#### Column 2: Candidate Profile & Application Preferences
1. **Experience Sliders:**
   * Total Experience (`#candExpSlider`): 0 to 15 Yrs with live label (`#candExpVal`).
   * Min Experience Filter (`#filterExpMinSlider`): 0 to 10 Yrs.
   * Max Experience Filter (`#filterExpMaxSlider`): 1 to 99 Yrs.
   * Checkboxes: `Include Fresher / Entry-Level (0-2 Yrs)` (`#checkFresher`) and `Strict Experience Matching` (`#checkStrictExp`).
2. **Preferred Locations Management:**
   * Multi-tag container (`#locationTagsContainer`): Renders removable location pills.
   * Input group (`#customLocationInput` + `#addLocationBtn`): Adds new search cities.
   * Checkboxes: `Prioritize Remote Roles` (`#checkPrioritizeRemote`) and `Strict City Only` (`#checkStrictLocation`).
3. **Compensation & Notice Period:**
   * Inputs for Expected CTC (`#candExpectedSalary`), Current CTC (`#candCurrentSalary`), Min Acceptable (`#candMinSalary`) in LPA.
   * Notice Period Dropdown (`#candNotice`): Immediate, 15, 30, 60, 90 Days.
4. **Target Job Roles & Keywords:**
   * Multi-tag container (`#roleTagsContainer`) and input group (`#customRoleInput` + `#addRoleBtn`).
5. **Contact Information & Social Profiles:**
   * Legal Full Name (`#candName`), Primary Email (`#candEmail`), Phone (`#candPhone`).
   * LinkedIn URL (`#candLinkedin`), GitHub URL (`#candGithub`), Portfolio URL (`#candPortfolio`).
6. **Action Bar:**
   * `💾 Save Details` (`#saveProfileBtn`): Calls `saveAllSettings()` and saves to `settings.yaml`.
   * `👁️ Review Details` (`#btnReviewProfile`): Opens `#profileReviewModal`.
   * `Save & Continue to Step 2 ➔` (`#btnSaveAndGoStep2`): Persists settings and switches to Tab 2.

---

### 3.4 Profile Review Modal (`#profileReviewModal`)

A modal dialog providing an audit view of candidate data before proceeding to platform logins.

* **Modal Header:** Shows title and close button (`✕`).
* **Section 1: Candidate & Contact Details:** 2-column grid showing Full Name (`#revCandName`), Email (`#revCandEmail`), Phone (`#revCandPhone`), Experience (`#revCandExp`), LinkedIn (`#revCandLinkedin`), and GitHub (`#revCandGithub`).
* **Section 2: Target Roles & Locations:** Visual pills showing selected roles (`#revRolesContainer`) and locations (`#revLocationsContainer`).
* **Section 3: Compensation & Experience Filters:** 4-column metrics grid showing Expected CTC, Current CTC, Min Acceptable CTC, Notice Period, Filter Experience Range, Freshers Allowed, Strict Matching, and Remote Priority.
* **Section 4: Extracted Skills Cloud (`#revSkillsContainer`):** Visual tags of all technical skills.
* **Section 5: Plain Text Resume Preview:**
  * Character count badge (`#revTextLength`).
  * Scrollable preview box (`#revResumeSnippet`) showing saved resume text.
* **Modal Footer:**
  * `✏️ Edit More Changes`: Closes the modal and remains in Tab 1.
  * `Save & Continue to Step 2 ➔` (`#btnReviewConfirmGoStep2`): Saves all settings, displays confirmation toast, and smoothly switches to Tab 2.

---

### 3.5 Tab 2: Hiring Platforms Switchboard (`#tab-platforms`)

Manages accounts and human OTP/CAPTCHA logins across the 6 supported job portals.

* **Switchboard Header:**
  * Title: *Step 2 of 3: Login to Your Job Search Accounts*.
  * Connected Counter Pill (`#platformsConnectedCounter`): Real-time count of connected platforms (e.g., `0 of 6 Connected` or `3 of 6 Connected`).
* **Platform Switchboard Grid (`#platformsGrid`):**
  * Renders 6 dedicated cards: **Naukri.com**, **LinkedIn**, **Indeed**, **Foundit**, **Shine.com**, and **Instahyre**.
  * **Card Elements:**
    * Platform logo and official name.
    * Status pill: Green `Connected` (with saved session size) or Gray `Disconnected`.
    * `🔑 Launch Login` Button: Calls `POST /api/platforms/login/{platform}`. Launches a visible Chrome window on the desktop. The backend watches for login completion and auto-saves cookies to `storage/data/sessions/<platform>.json`.
    * `↺` Reset Button: Calls `POST /api/platforms/reset` to delete stored credentials and reset session state.
* **Bottom Stepper Navigation:**
  * `⬅ Back to Step 1: Profile` (`#btnBackToStep1`): Navigates back to Tab 1.
  * `Continue to Step 3: Run Agent ➔` (`#btnGoToStep3`): Navigates to Tab 3.

---

### 3.6 Tab 3: Automation Control Deck & Live Streaming Terminal (`#tab-control`)

Orchestrates execution, 24/7 background scheduling, and live console monitoring.

* **Quota Exceeded Warning Banner (`#tab3QuotaWarning`):**
  * Hidden by default; appears when daily Free applications are exhausted.
  * Shows warning title, description, and an `Upgrade / Enter Key ➔` button.
* **24/7 Master Agent Autonomous Daemon Card:**
  * Status Badge (`#masterDaemonStatusBadge`): Shows `Daemon Idle` or `Daemon Active` with an animated pulse dot (`#masterDaemonPulseDot`).
  * Live Metrics Grid (4 columns):
    1. *Current Cycle Phase* (`#daemonPhaseText`): `Idle`, `Scrape`, `Score`, or `Apply`.
    2. *Interval Schedule* (`#daemonIntervalText`): Default `Every 1 Hour`.
    3. *Next Scheduled Run* (`#daemonNextRunText`): Real-time countdown.
    4. *Cycles Completed* (`#daemonCompletedCyclesText`): Integer count of completed passes.
  * Daemon Action Buttons:
    * `▶ Start 24/7 Master Agent` (`#btnStartMasterDaemon`): Calls `POST /api/scheduler/start`.
    * `⚡ Trigger Cycle Now` (`#btnTriggerCycleNow`): Calls `POST /api/scheduler/trigger`.
    * `⏹ Stop Master Daemon` (`#btnStopMasterDaemon`): Calls `POST /api/scheduler/stop`.
* **Modular Action Deck Grid (4 cards):**
  1. **End-to-End Pipeline Card:** `Run Full Agent` button (`#btnRunAll`). Executes Scrape ➔ Rank ➔ Apply.
  2. **Scrape Postings Card:** `Scrape Jobs Only` button (`#btnScrape`). Queries portals and saves postings to `agent.db`.
  3. **Groq LLM Scoring Card:** `Score Jobs Only` button (`#btnRank`). Compares jobs against `resume.txt`.
  4. **Autonomous Application Card:** `Apply Qualified Only` button (`#btnApply`). Launches browser auto-apply for qualified jobs.
  * **Emergency Stop Button (`#btnStopAgent`):** Calls `POST /api/agent/stop` to terminate running subprocesses.
* **Live Streaming Terminal Console (`#terminalConsole`):**
  * Real-time output streaming from `GET /api/agent/logs`.
  * Log Filter Buttons: `All`, `Scrape`, `Rank`, and `Apply`.
  * `Clear Console` Button (`#btnClearLogs`).

---

### 3.7 Tab 4: Job Discoveries & Application History Tracker (`#tab-jobs`)

Comprehensive searchable table of all job postings and submission proof.

* **KPI Summary Header Cards:**
  * *Total Jobs Tracked* (`#statTotalJobs`): Count of all discovered listings.
  * *Applications Submitted* (`#statAppliedJobs`): Total applied jobs.
  * *Groq LLM Qualified* (`#statScoredJobs`): Jobs scoring $\ge 75\%$.
  * *Company Redirects* (`#statRedirects`): Roles marked for manual external application.
  * *Average Fit Score* (`#statAvgScore`): Mean score percentage.
* **Search & Multi-Filter Bar:**
  * Search Bar (`#jobSearchInput`): Filters by title, company, or city with 350ms debounce.
  * Platform Selector (`#filterPlatform`): Filter by portal or `All Platforms`.
  * Status Selector (`#filterStatus`): Filter by `All`, `Discovered`, `Scored`, `Applied`, `Already Applied`, `Skipped`, `Failed`.
  * Min Score Input (`#filterScoreMin`): Filter by minimum fit score.
* **Interactive Jobs Table (`#jobsTable`):**
  * Columns: Title, Company, Platform, Location, Score (color-coded badge), Status, Proof Link, and Timestamp.
  * Inline Status Selector: Update job status directly; persists to database and Excel.
  * Proof Column: Displays a clickable screenshot preview link for submitted applications.
* **Pagination Controls:**
  * `#btnPagePrev` & `#btnPageNext`: Navigate pages.
  * `#pageIndicator`: Displays `Page X of Y`.

---

### 3.8 Global Toast Notification System (`#toastContainer`)

Non-intrusive floating toasts positioned at the bottom-right of the screen.
* Types: `info` (blue), `success` (green), `error` (red), and `warning` (amber).
* Auto-dismisses after 4 seconds; supports manual close (`✕`).

---

## 4. Page 3: Premium Monetization & Checkout Pages

AutoApply AI provides complete monetization infrastructure: modal-based upgrades, license activation, and a standalone checkout page.

### 4.1 In-App Pro Upgrade Modal (`#proUpgradeModal`)
* **Triggered by:** Header `⚡ Upgrade to Pro`, Tab 3 quota warning, or landing page links.
* **Layout:** Side-by-side plan comparison cards:
  * **Free Starter Card:** Current plan details with active checkmarks.
  * **Pro Autonomous Card:** Highlighted card displaying ₹1.00 test pricing and key benefits:
    * Unlimited applications (zero daily caps).
    * 24/7 background hourly daemon.
    * All 6 job platforms.
    * Groq LLM screening answers.
    * Anti-bot stealth jitter.
    * Live Excel tracking.
  * **Primary Action:** `💳 Pay ₹1.00 & Upgrade via UPI / QR ➔` (`#btnProModalUpgrade`). Calls `upgradeToProWithRazorpay()`.
  * **Secondary Options:** `🔑 Have a License Key? Activate Here` (switches to `#subscriptionModal`) and `Continue with Free Plan`.

### 4.2 Subscription & License Activation Modal (`#subscriptionModal`)
* **Triggered by:** Header `💎 Plans & Quota` or links in upgrade dialogs.
* **Layout:**
  * Active Plan Overview: Shows tier, expiry date, and status.
  * Daily Usage Bar: Visual percentage bar showing consumed vs. available daily quota.
  * License Key Activation Form:
    * Input field (`#licenseKeyInput`): Enter alphanumeric license key.
    * Button (`#btnActivateLicense`): Calls `POST /api/subscription/activate-license`. Displays success toast and updates quota on confirmation.

---

### 4.3 Dedicated Pro Checkout Page (`/checkout`)

*Served via `frontend/public/checkout.html`.*

A dedicated checkout page for candidates completing the Pro Tier activation via Razorpay.

```
+---------------------------------------------------------------------------------------------------+
|  [⚡ AutoApply AI]                                                            [← Back to Dashboard] |
+---------------------------------------------------------------------------------------------------+
|                                                                                                   |
|                                    [⚡ PRO TIER ACTIVATION]                                       |
|                                 Unlock Autonomous Pro Agent                                       |
|             Complete the ₹1.00 verification payment below to activate unlimited access.          |
|                                                                                                   |
|             +-----------------------------------------------------------------------+             |
|             |  ACCOUNT SIGNED IN:  Rahul Sharma (candidate@example.com)             |             |
|             +-----------------------------------------------------------------------+             |
|             |  WHAT PRO TIER INCLUDES:                                              |             |
|             |  ✔ Unlimited Applications (No daily cap)                              |             |
|             |  ✔ Hourly Auto-Daemon (Runs every 1 hour)                             |             |
|             |  ✔ All 6 Job Portals (Naukri, LinkedIn, Indeed, Shine, Foundit, etc.) |             |
|             |  ✔ Groq LLM Neural Scoring & Screening Answers                        |             |
|             +-----------------------------------------------------------------------+             |
|             |  TOTAL PAYABLE AMOUNT:   ₹1.00 INR                                    |             |
|             |  Instant UPI QR (GPay, PhonePe, Paytm), Cards, Netbanking             |             |
|             +-----------------------------------------------------------------------+             |
|             |  [ 💳 Pay ₹1.00 & Activate Pro Access ]                               |             |
|             |  [ 🌱 Continue with Free Plan (10 apps/day) ]                         |             |
|             +-----------------------------------------------------------------------+             |
|                                                                                                   |
+---------------------------------------------------------------------------------------------------+
```

#### Detailed Checkout Features:
1. **Header Navigation:** Clean top bar with brand logo and a `← Back to Launching Page` return anchor.
2. **Account Validation & User Chip (`#checkoutUserEmail`):**
   * On page load, calls `GET /api/auth/me`. If unauthenticated, redirects to `/?auth=signup&plan=pro`.
   * If the candidate is already Pro, immediately redirects to `/app`.
   * Displays the active candidate's name and email with a `Switch Account` option (`handleLogout()`).
3. **Pro Tier Inclusions Box:** Bulleted list detailing unlimited applications, hourly daemon, all 6 portals, and Groq LLM intelligence.
4. **Order Summary Card:** Prominently displays the total payable amount (`₹1.00 INR`) with supported payment options.
5. **Razorpay Payment Trigger (`#btnPayCheckout`):**
   * Calls `POST /api/payments/create-order` with `{ plan_id: "pro" }`.
   * Initializes the official Razorpay Checkout SDK (`new Razorpay(options)`).
   * Prefills candidate name and email.
   * On payment success, sends `razorpay_payment_id`, `razorpay_order_id`, and `razorpay_signature` to `POST /api/payments/verify`.
   * On cryptographic verification, displays success toast and redirects to `/app` with Pro tier enabled.
6. **Secondary Action:** `🌱 Continue with Free Plan` button for casual testing without payment.

---

## 5. Complete Frontend-to-Backend API Integration Matrix

Every user interaction in the frontend maps to a backend endpoint:

| UI Screen / Component | User Action | API Route | HTTP Method | Request Payload | Response Data & UI State Impact |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **Landing: Sign Up** | Submit Registration | `/api/auth/register` | `POST` | `{ name, email, password, plan }` | Sets cookie; redirects to `/`. Resets stale portal sessions & dashboard stats. |
| **Landing: Sign In** | Submit Login | `/api/auth/login` | `POST` | `{ email, password }` | Sets cookie; redirects to `/`. Clears old session files for a fresh session. |
| **Dashboard: Navbar** | Page Load / Refresh | `/api/auth/me` | `GET` | *None* | Verifies authentication; updates user profile, plan badge, and quota pills. |
| **Dashboard: Navbar** | Click Sign Out | `/api/auth/logout` | `POST` | *None* | Clears cookies and local session; redirects to `/landing`. |
| **Tab 1: Resume Upload**| Drag & Drop Resume | `/api/resume/upload` | `POST` | `multipart/form-data (file)` | Extracts text and metadata; auto-populates editor and skills cloud. |
| **Tab 1: Resume Text**  | Load Profile Page | `/api/resume` | `GET` | *None* | Returns saved resume text and metadata; populates `#resumeTextArea`. |
| **Tab 1: Resume Text**  | Click Save Changes | `/api/resume` | `POST` | `{ content: string }` | Updates `resume.txt` permanently; shows confirmation toast. |
| **Tab 1: Preferences**  | Page Load | `/api/config` | `GET` | *None* | Populates sliders, checkboxes, location pills, and CTC fields from `settings.yaml`. |
| **Tab 1: Preferences**  | Click Save Details | `/api/config` | `POST` | JSON configuration object | Persists search keywords, locations, CTC, and filters to `settings.yaml`. |
| **Tab 2: Switchboard**  | View Platforms Tab | `/api/platforms` | `GET` | *None* | Updates connection status pills and cookie file sizes for all 6 portals. |
| **Tab 2: Launch Login** | Click Launch Login | `/api/platforms/login/{platform}` | `POST` | *None* | Spawns visible browser for human login; backend auto-detects auth cookies. |
| **Tab 2: Reset Session**| Click Reset Button | `/api/platforms/reset` | `POST` | `{ platform: "code" }` | Deletes stored session file; flips card to disconnected. |
| **Tab 3: Execution**    | Run Full Agent / Modular | `/api/agent/run` | `POST` | `{ action: "run"\|"scrape"\|"rank"\|"apply" }` | Starts engine background process; initiates live terminal streaming. |
| **Tab 3: Emergency Stop**| Click Stop Process | `/api/agent/stop` | `POST` | *None* | Terminates running Python/Playwright processes safely. |
| **Tab 3: Live Logs**    | Polling interval | `/api/agent/logs` | `GET` | `?offset=X` | Appends real-time log lines to terminal console `#terminalConsole`. |
| **Tab 3: Scheduler**    | Click Start Daemon | `/api/scheduler/start` | `POST` | *None* | Activates 24/7 hourly background scheduler daemon. |
| **Tab 3: Scheduler**    | Click Stop Daemon | `/api/scheduler/stop` | `POST` | *None* | Halts hourly background scheduler daemon. |
| **Tab 3: Scheduler**    | Trigger Cycle Now | `/api/scheduler/trigger` | `POST` | *None* | Immediately triggers one scheduled cycle out-of-band. |
| **Tab 4: Jobs Tracker** | Filter / Search / Page | `/api/jobs` | `GET` | `?page=&platform=&status=&search=&min_score=` | Renders paginated jobs table with scores, status pills, and proof links. |
| **Tab 4: KPI Stats**    | Dashboard Polling | `/api/stats` | `GET` | *None* | Updates total jobs, applied jobs, scored jobs, and average fit score. |
| **Tab 4: Update Status**| Change Status Dropdown | `/api/jobs/{id}/status` | `POST` | `{ status: "string" }` | Updates job lifecycle status in SQLite database and Excel workbook. |
| **Navbar: Export Excel**| Click Download Excel | `/api/export/excel` | `GET` | *None* | Generates and downloads `job_applications.xlsx` containing application audit logs. |
| **Checkout: Create Order**| Click Pay Button | `/api/payments/create-order` | `POST` | `{ plan_id: "pro" }` | Creates Razorpay order and returns official `order_id`. |
| **Checkout: Verify Pay**| Razorpay Handler | `/api/payments/verify` | `POST` | `{ razorpay_payment_id, razorpay_order_id, razorpay_signature }` | Validates HMAC signature; upgrades account to Pro; redirects to `/app`. |
| **Modal: Activate Key** | Submit License Key | `/api/subscription/activate-license` | `POST` | `{ license_key: "string" }` | Validates key; upgrades entitlement; updates UI quota bar. |

---

*Document compiled and verified against AutoApply AI 2.0 codebase.*
