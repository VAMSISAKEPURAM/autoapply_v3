@echo off
setlocal
cd /d "%~dp0\..\.."
echo [INFO] Opening Shine.com interactive login session...
python -m agent.main login --site shine
pause

