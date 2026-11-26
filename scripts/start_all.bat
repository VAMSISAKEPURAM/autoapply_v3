@echo off
setlocal
cd /d "%~dp0\.."

echo =======================================================
echo          AutoApply AI - Multi-Platform Suite          
echo =======================================================
echo [1/3] Activating virtual environment...
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

echo [2/3] Starting Backend API Server in new window...
start "AutoApply AI Backend" cmd /c "venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000"

echo [3/3] Waiting for Backend to be ready...
timeout /t 3 /nobreak >nul

echo [INFO] Launching Dashboard in browser...
start http://127.0.0.1:8000/

echo.
echo AutoApply AI is now running:
echo - Dashboard UI: http://127.0.0.1:8000/
echo - REST API Docs: http://127.0.0.1:8000/docs
echo.
pause

