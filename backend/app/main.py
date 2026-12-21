"""
Backend Main Application Entrypoint: FastAPI REST API server.
Coordinates API routes, database connections, and communication between Frontend and AI Agent.
"""
import sys
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse

# Ensure repository root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.core.config import HOST, PORT, REPO_ROOT, ENV, ALLOWED_ORIGINS, SCREENSHOTS_DIR
from backend.app.core.logging import setup_logger
from backend.app.database.db import init_db

# Import API Routers
from backend.app.api.routes.auth import router as auth_router
from backend.app.api.routes.agent import router as agent_router
from backend.app.api.routes.platforms import router as platforms_router
from backend.app.api.routes.jobs import router as jobs_router
from backend.app.api.routes.config import router as config_router
from backend.app.api.routes.payment import router as payment_router
from backend.app.api.routes.scheduler import router as scheduler_router

logger = setup_logger("main")

app = FastAPI(
    title="AI Job Application Agent API",
    description="Backend API and Agent Orchestration Service",
    version="2.0.0"
)

# Enable CORS (restricted in production, permissive in local development)
cors_origins = ALLOWED_ORIGINS if ENV == "production" else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Apply standard HTTP security headers across all responses."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if ENV == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

# Include API Routers
app.include_router(auth_router)
app.include_router(agent_router)
app.include_router(platforms_router)
app.include_router(jobs_router)
app.include_router(config_router)
app.include_router(payment_router)
app.include_router(scheduler_router)

# Mount frontend build (dist) and legacy static directory if present
FRONTEND_DIR = REPO_ROOT / "frontend"
FRONTEND_DIST = FRONTEND_DIR / "dist"
FRONTEND_PUBLIC = FRONTEND_DIR / "public"

if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

if FRONTEND_PUBLIC.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_PUBLIC)), name="static")

if SCREENSHOTS_DIR.exists():
    app.mount("/screenshots", StaticFiles(directory=str(SCREENSHOTS_DIR)), name="screenshots")


def _serve_spa_index():
    """Serve built React SPA index.html if present, falling back to public/index.html."""
    dist_index = FRONTEND_DIST / "index.html"
    if dist_index.exists():
        with open(dist_index, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    public_index = FRONTEND_PUBLIC / "index.html"
    if public_index.exists():
        with open(public_index, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return None


@app.on_event("startup")
async def on_startup():
    """Initialize database schemas upon server startup."""
    init_db()
    logger.info("Database schemas initialized. Backend API Server ready.")


@app.get("/health")
async def health_check():
    """Health check endpoint for container and uptime monitors."""
    return {"status": "ok", "service": "backend-api", "version": "2.0.0"}


@app.get("/", response_class=HTMLResponse)
@app.get("/app", response_class=HTMLResponse)
@app.get("/app/{full_path:path}", response_class=HTMLResponse)
@app.get("/landing", response_class=HTMLResponse)
@app.get("/features", response_class=HTMLResponse)
@app.get("/how-it-works", response_class=HTMLResponse)
@app.get("/tutorials", response_class=HTMLResponse)
@app.get("/pricing", response_class=HTMLResponse)
@app.get("/faq", response_class=HTMLResponse)
@app.get("/terms", response_class=HTMLResponse)
@app.get("/privacy", response_class=HTMLResponse)
@app.get("/refunds", response_class=HTMLResponse)
@app.get("/contact", response_class=HTMLResponse)
@app.get("/login", response_class=HTMLResponse)
@app.get("/register", response_class=HTMLResponse)
@app.get("/checkout", response_class=HTMLResponse)
async def serve_spa_routes():
    """Serve the React SPA entrypoint for all frontend routes."""
    spa_resp = _serve_spa_index()
    if spa_resp is not None:
        return spa_resp
    return HTMLResponse(
        """
        <html>
            <head><title>AutoApply AI Backend API</title></head>
            <body style="font-family:sans-serif; background:#080B14; color:#f8fafc; padding:40px; text-align:center;">
                <h1>AutoApply AI Backend API Server</h1>
                <p>Status: <strong>Online & Operational</strong></p>
                <p><a href="/docs" style="color:#35C8F4;">Explore Interactive API Docs (Swagger UI)</a></p>
            </body>
        </html>
        """,
        status_code=200
    )


def run_server(host: str = HOST, port: int = PORT):
    """Run backend using uvicorn."""
    import uvicorn
    uvicorn.run("backend.app.main:app", host=host, port=port, reload=False, log_level="info")


if __name__ == "__main__":
    run_server()

