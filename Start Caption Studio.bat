@echo off
title Caption Studio
cd /d "%~dp0"
set HF_HUB_DISABLE_IMPLICIT_TOKEN=1
start "" powershell -NoProfile -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:8000'"
".venv\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8000
pause
