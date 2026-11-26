@echo off
setlocal
cd /d "%~dp0\.."

echo [INFO] Activating virtual environment...
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

echo [INFO] Launching AutoApply AI Autonomous Agent Cycle...
python -m agent.main run %*
pause

