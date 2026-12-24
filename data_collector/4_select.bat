@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 (
  echo Python not found. Install Python 3.10+ and tick "Add python.exe to PATH".
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -c "import httpx, yaml, bs4, openpyxl, sqlalchemy" 2>nul || ".venv\Scripts\python.exe" -m pip install -r requirements.txt
".venv\Scripts\python.exe" -m selection run
echo.
if exist "candidates.csv" ".venv\Scripts\python.exe" -m selection check candidates.csv
echo.
if exist "out" start "" "out"
pause
