@echo off
setlocal
title Renew Weekly GitHub YouTube Check
cd /d "%~dp0" || exit /b 1
where python.exe >nul 2>nul
if errorlevel 1 (
  echo Install Python 3.11 or later and add it to PATH.
  pause
  exit /b 1
)
if /i "%~1"=="--check-only" goto check
python.exe -I -B -u "%~dp0renew_weekly.py"
set "result=%errorlevel%"
echo.
if not "%result%"=="0" echo Renewal was not confirmed. Check the message above.
pause
exit /b %result%
:check
python.exe -I -B -u "%~dp0renew_weekly.py" --check-only
exit /b %errorlevel%
