# AutoApply AI — API Integration Matrix

| Frontend Page | UI Element | Action | API Endpoint | Method | Expected Result | Test Status |
|---|---|---|---|---|---|---|
| Landing / Nav | Sign In / Get Started | Navigate & check session | `/api/auth/me` | `GET` | Returns auth status & entitlement | PASS |
| Auth (`/login`) | Sign In Form | Submit credentials | `/api/auth/login` | `POST` | Sets HTTP-only cookie, redirects `/app/overview` | PASS |
| Auth (`/register`) | Register Form | Create account + plan | `/api/auth/register` | `POST` | Creates user, sets cookie, redirects | PASS |
| App Sidebar | Sign Out Button | End session | `/api/auth/logout` | `POST` | Clears cookie & redirects `/login` | PASS |
| Profile (`/app/profile`) | Resume Dropzone | Upload PDF/DOCX/TXT | `/api/resume/upload` | `POST` | Extracts text & metadata, updates UI | PASS |
| Profile (`/app/profile`) | Resume Text Editor | Save manual resume text | `/api/resume` | `POST` | Persists `resume.txt` | PASS |
| Profile (`/app/profile`) | Page Load | Load resume & metadata | `/api/resume` | `GET` | Populates editor & insights | PASS |
| Profile & Settings | Save Changes | Persist candidate config | `/api/config` | `POST` | Writes `settings.yaml` | PASS |
| Profile & Settings | Page Load | Load candidate config | `/api/config` | `GET` | Populates form controls | PASS |
| Platforms (`/app/platforms`) | Page Load / Poll | Fetch 6 portal statuses | `/api/platforms` | `GET` | Displays Connected/Disconnected states | PASS |
| Platforms (`/app/platforms`) | Launch Login (x6) | Open visible browser | `/api/platforms/login/{platform}` | `POST` | Spawns Chrome login for target portal | PASS (Mocked Popen) |
| Platforms (`/app/platforms`) | Reset / Reset All | Clear session cookies | `/api/platforms/reset` | `POST` | Deletes session JSON & updates UI | PASS |
| Automation (`/app/automation`) | Run / Scrape / Rank / Apply | Start agent module | `/api/agent/run` | `POST` | Starts agent subprocess with action | PASS (Mocked Popen) |
| Automation (`/app/automation`) | Emergency Stop | Terminate agent | `/api/agent/stop` | `POST` | Stops running subprocess | PASS (Mocked Popen) |
| Automation (`/app/automation`) | Live Terminal | Poll execution logs | `/api/agent/logs` | `GET` | Streams & filters log lines | PASS |
| Automation (`/app/automation`) | Start Master Agent | Start 24/7 daemon | `/api/scheduler/start` | `POST` | Activates hourly scheduler | PASS (Mocked) |
| Automation (`/app/automation`) | Trigger Cycle Now | Run immediate cycle | `/api/scheduler/trigger` | `POST` | Triggers out-of-band cycle | PASS (Mocked) |
| Automation (`/app/automation`) | Stop Master Agent | Stop 24/7 daemon | `/api/scheduler/stop` | `POST` | Halts hourly scheduler | PASS (Mocked) |
| Jobs (`/app/jobs`) | Search, Filter, Page | Query jobs table | `/api/jobs` | `GET` | Returns paginated filtered jobs | PASS |
| Jobs (`/app/jobs`) | Status Dropdown | Update job status | `/api/jobs/{id}/status` | `POST` | Persists status in SQLite & updates stats | PASS |
| Overview, Jobs, Analytics | KPI Cards & Charts | Fetch aggregate counts | `/api/stats` | `GET` | Displays real DB totals & breakdown | PASS |
| Overview, Jobs, Analytics | Download Excel | Export `.xlsx` report | `/api/jobs/export` & `/api/export/excel` | `GET` | Downloads `job_applications.xlsx` | PASS |
| Subscription (`/app/subscription`) | Activate License | Submit license key | `/api/payment/license/activate` & `/api/subscription/activate-license` | `POST` | Validates key & upgrades entitlement | PASS |
| Checkout (`/checkout`) | Pay ₹1.00 Button | Create Razorpay order | `/api/payments/create-order` | `POST` | Returns `order_id`, `amount`, `key_id` | PASS |
| Checkout (`/checkout`) | Payment Handler | Verify signature | `/api/payments/verify` | `POST` | Verifies HMAC/mock sig & activates Pro | PASS |
