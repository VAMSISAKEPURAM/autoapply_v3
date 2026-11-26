@echo off
setlocal EnableDelayedExpansion
title AutoApply AI - Multi-Platform Autonomous Job Suite
cd /d "%~dp0"

echo ========================================================================
echo          AutoApply AI - Multi-Platform Autonomous Job Suite
echo ========================================================================
echo.

if exist "venv\Scripts\python.exe" (
    set "PYTHON_EXE=venv\Scripts\python.exe"
) else (
    set "PYTHON_EXE=python"
)

:: If user explicitly passed CLI arguments (e.g. start_applying.bat run/apply/scrape)
if not "%~1"=="" (
    echo [INFO] Running CLI mode: %*
    "%PYTHON_EXE%" -m agent.main %*
    goto :end
)

:: Check if server is actually LISTENING on port 8000
netstat -ano | findstr "LISTENING" | findstr ":8000 " >nul
if errorlevel 1 (
    echo [INFO] Starting AutoApply AI server on http://127.0.0.1:8000 ...

    if not exist "storage\data\active_user.json" (
        echo [INFO] No active session detected. Browser will open at /landing once ready...
        start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for($i=0;$i -lt 40;$i++){try{$r=Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health' -UseBasicParsing -TimeoutSec 1;if($r.StatusCode -eq 200){Start-Process 'http://127.0.0.1:8000/landing';break}}catch{};Start-Sleep -Milliseconds 500}"
    ) else (
        echo [INFO] Active user session detected. Browser will open Dashboard once ready...
        start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for($i=0;$i -lt 40;$i++){try{$r=Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health' -UseBasicParsing -TimeoutSec 1;if($r.StatusCode -eq 200){Start-Process 'http://127.0.0.1:8000/';break}}catch{};Start-Sleep -Milliseconds 500}"
    )

    echo.
    echo ========================================================================
    echo                    LIVE APPLICATION SERVER LOGS
    echo ========================================================================
    echo  Server URL: http://127.0.0.1:8000/
    echo  Live actions, requests, and agent activity stream directly below.
    echo  Close this window or press Ctrl+C to stop the application.
    echo ========================================================================
    echo.

    "%PYTHON_EXE%" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
) else (
    echo [OK] AutoApply AI server is already running on port 8000.

    if not exist "storage\data\active_user.json" (
        start http://127.0.0.1:8000/landing
    ) else (
        start http://127.0.0.1:8000/
    )

    echo.
    echo ========================================================================
    echo                    LIVE AGENT EXECUTION LOGS
    echo ========================================================================
    echo  Streaming real-time agent activity. Press Ctrl+C to exit.
    echo ========================================================================
    echo.

    "%PYTHON_EXE%" -u -c "import time, sys; from agent.utils.utils import LOGS_DIR; log_f = LOGS_DIR / 'agent.log'; log_f.parent.mkdir(parents=True, exist_ok=True); (open(log_f, 'a').close() if not log_f.exists() else None); f = open(log_f, 'r', encoding='utf-8', errors='replace'); f.seek(0, 2); print('[READY] Watching live agent activity...'); [sys.stdout.write(f.readline()) or time.sleep(0.5) for _ in iter(int, 1)]"
)

:end
