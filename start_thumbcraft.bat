@echo off
start "THUMBCRAFT Backend" .venv\Scripts\uvicorn app.main:app --app-dir backend --port 8001
cd frontend && npm run dev
