@echo off
setlocal
cd /d "%~dp0\.."

echo [INFO] Launching AutoApply AI Dashboard in default browser...
start http://127.0.0.1:8000/
echo [INFO] Dashboard opened at http://127.0.0.1:8000/
timeout /t 3 >nul

