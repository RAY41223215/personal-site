@echo off
setlocal
cd /d "%~dp0"

echo ===== Fetch ThingSpeak data and push to Git =====
python fetch_data.py --push
if errorlevel 1 (
    echo.
    echo Operation failed.
    pause
    exit /b 1
)

echo.
echo ===== Operation complete =====
pause
