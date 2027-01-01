@echo off
python --version || (echo Install Python 3.11/3.12 & pause & exit /b)
node --version || (echo Install Node LTS & pause & exit /b)
ffmpeg -version || (echo Install FFmpeg, add to PATH & pause & exit /b)
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
cd frontend && npm install && cd ..
echo Done. Run start_thumbcraft.bat
pause
