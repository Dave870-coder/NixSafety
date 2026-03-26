@echo off
setlocal
cd /d "%~dp0"

echo [NixSafety] Preparing desktop app...

if not exist ".venv\Scripts\python.exe" (
  echo [NixSafety] Creating virtual environment...
  py -3 -m venv .venv 2>nul
  if errorlevel 1 (
    python -m venv .venv
    if errorlevel 1 goto :error
  )
)

".venv\Scripts\python.exe" -c "import tkinterdnd2, requests" 1>nul 2>nul
if errorlevel 1 (
  echo [NixSafety] Installing dependencies...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  if errorlevel 1 goto :error
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto :error
)

echo [NixSafety] Launching desktop app...
start "NixSafety Desktop" ".venv\Scripts\pythonw.exe" "app.py"
exit /b 0

:error
echo.
echo [NixSafety] Startup failed. Check Python installation and network connectivity.
pause
exit /b 1
