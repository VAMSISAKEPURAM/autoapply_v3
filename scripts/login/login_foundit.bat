@echo off
setlocal
cd /d "%~dp0\..\.."
echo [INFO] Opening Foundit interactive login session...
python -m agent.main login --site foundit
pause

