@echo off
cd /d "%~dp0"

echo ===== Git push =====
git status

set /p commit_message="Commit message: "
if "%commit_message%"=="" (
  echo Commit message cannot be empty.
  pause
  exit /b 1
)

git add -A
git commit -m "%commit_message%"
if errorlevel 1 (
  echo Commit failed or there is no change to commit.
  pause
  exit /b 1
)

git push
if errorlevel 1 (
  echo Push failed.
  pause
  exit /b 1
)

echo.
echo ===== Push complete =====
pause
