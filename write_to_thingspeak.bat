@echo off
setlocal
cd /d "%~dp0"

python write_thingspeak.py %*
if errorlevel 1 (
    echo.
    pause
    exit /b 1
)

echo.
pause
