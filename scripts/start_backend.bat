@echo off
setlocal
cd /d "%~dp0\.."

echo [INFO] Activating virtual environment...
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

echo [INFO] Starting AutoApply AI Backend REST Server on port 8000...
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
pause

