@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo Please run 1_setup.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m collector demo
pause
