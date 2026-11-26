@echo off
setlocal
cd /d "%~dp0\..\.."
echo [INFO] Opening Instahyre interactive login session...
python -m agent.main login --site instahyre
pause

