@echo off
setlocal
cd /d "%~dp0\.."

echo [INFO] Activating virtual environment...
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

echo [INFO] Launching AutoApply AI Direct Job Application...
python -m agent.main apply %*
pause

