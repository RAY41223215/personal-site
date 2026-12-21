@echo off
cd /d "%~dp0"

start "Personal Site" python -m http.server 5500
timeout /t 1 /nobreak >nul
start "" http://localhost:5500
