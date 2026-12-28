@echo off
cd /d "%~dp0"
if not exist backend\.env (echo Run setup first. See README.md. & pause & exit /b 1)
start "HostelEase API" /D "%CD%\backend" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
cd frontend
call npm run dev
