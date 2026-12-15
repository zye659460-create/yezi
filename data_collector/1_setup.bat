@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if errorlevel 1 goto nopython
if not exist ".venv\Scripts\python.exe" (
  echo [1/3] Creating virtual environment .venv ...
  %PY% -m venv .venv
  if errorlevel 1 goto nopython
)
echo [2/3] Installing packages, please wait ...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto pipfail
echo [3/3] Connect to Supabase
".venv\Scripts\python.exe" -m collector setup-db
if errorlevel 1 goto end
echo.
echo Done. Next: double-click 2_demo.bat
goto end

:nopython
echo Python 3.10 or newer was not found.
echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH", then run this file again.
goto end

:pipfail
echo Package installation failed. Check your network connection and run this file again.

:end
pause
