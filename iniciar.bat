@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" scripts\git_catalog_local.py >nul 2>&1
".venv\Scripts\python.exe" -m uvicorn servidor:app --host 127.0.0.1 --port 8765
