@echo off
setlocal
cd /d "%~dp0\..\.."
echo [INFO] Opening LinkedIn interactive login session...
python -m agent.main login --site linkedin
pause

