# AutoApply AI - Backend API & Coordination Layer

The backend is built with FastAPI and SQLite. It acts as the central gateway coordinating client requests from the Frontend and execution commands sent to the AI Agent.

## Directory Structure

```text
backend/
├── app/
│   ├── api/
│   │   ├── routes/              # Modular FastAPI route controllers
│   │   │   ├── agent.py         # Autonomous workflow trigger & monitor
│   │   │   ├── auth.py          # Session and user profile auth
│   │   │   ├── config.py        # Settings and credentials management
│   │   │   ├── jobs.py          # Paginated job tracking & Excel export
│   │   │   ├── payment.py       # Razorpay orders and webhook verifications
│   │   │   ├── platforms.py     # Login sessions and platform telemetry
│   │   │   └── scheduler.py     # Background daemon controls
│   │   └── dependencies/        # Auth & parameter injection dependencies
│   ├── core/                    # Environment, security, and logging config
│   ├── database/                # SQLite connection pools & schema migrations
│   ├── models/                  # Pydantic data schemas
│   ├── services/                # Business logic isolating routes from data
│   └── main.py                  # ASGI server entrypoint
└── requirements.txt             # Python dependencies for backend service
```

## Running the Backend

```bash
# Using uvicorn directly
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# Or using the root startup script
scripts/start_backend.bat
```

Interactive Swagger documentation is available at `http://127.0.0.1:8000/docs`.

