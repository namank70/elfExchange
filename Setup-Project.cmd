@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Project Python dependencies are ready. No server was started.
exit /b 0
:failed
echo Setup failed. Read the error above before starting a server.
pause
exit /b 1
