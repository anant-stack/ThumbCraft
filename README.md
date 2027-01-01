# THUMBCRAFT AI
Free-first video-matched thumbnail studio. Upload video, extract frames, 4 styles, editor, brand kit, quality score, JPG/PNG 1280x720 export.
## Run (Linux)
Backend: .venv/bin/uvicorn app.main:app --app-dir backend --port 8001
Frontend: cd frontend && npm run dev (localhost:5174)
## Windows
See WINDOWS_SETUP.md — not yet tested on Windows.
## Limits
Direct MP4/MOV/WEBM URLs only; no YouTube/Instagram downloading. Face detection pending. Drag coordinates approximate. Quality score heuristic, not CTR.
