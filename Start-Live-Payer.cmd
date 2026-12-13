@echo off
cd /d "%~dp0"
python -u launch_live.py payer %*
if errorlevel 1 (
  pause
  exit /b 1
)
exit /b 0
