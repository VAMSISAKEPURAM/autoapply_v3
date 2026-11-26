@echo off
setlocal
cd /d "%~dp0\..\.."
echo [INFO] Opening Indeed interactive login session...
python -m agent.main login --site indeed
pause

