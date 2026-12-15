@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo Please run 1_setup.bat first.
  pause
  exit /b 1
)
if not exist "inbox\manual_inbox" mkdir "inbox\manual_inbox"
".venv\Scripts\python.exe" -m collector run manual_inbox
echo.
".venv\Scripts\python.exe" -m collector latest product_heat
echo.
".venv\Scripts\python.exe" -m collector status
pause
