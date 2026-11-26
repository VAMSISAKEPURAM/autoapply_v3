@echo off
setlocal
cd /d "%~dp0\..\.."
echo [INFO] Opening Naukri interactive login session...
python -m agent.main login --site naukri
pause

