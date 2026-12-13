@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,segno,requests,httpx" >nul 2>&1
if errorlevel 1 ".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -u run_workshop.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Workshop startup failed. The error above explains what needs attention.
pause
exit /b 1
