@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

echo [NixSafety] Building Windows executable...

set "PY_EXE=.venv\Scripts\python.exe"
if not exist "%PY_EXE%" (
  echo [NixSafety] Python virtual environment not found at .venv.
  echo [NixSafety] Run Start_NixSafety_Desktop.bat first, then retry.
  pause
  exit /b 1
)

"%PY_EXE%" -m pip install --disable-pip-version-check --quiet pyinstaller >nul 2>nul
if errorlevel 1 (
  echo [NixSafety] Failed to ensure PyInstaller is installed.
  pause
  exit /b 1
)

echo [NixSafety] Running PyInstaller...
"%PY_EXE%" -m PyInstaller --noconfirm --clean --noconsole --onefile --name NixSafetyDesktop Start_NixSafety.pyw
if errorlevel 1 (
  echo [NixSafety] Build failed.
  pause
  exit /b 1
)

if not exist "dist\NixSafetyDesktop.exe" (
  echo [NixSafety] Build finished but dist\NixSafetyDesktop.exe was not found.
  pause
  exit /b 1
)

echo [NixSafety] Build successful:
echo   %cd%\dist\NixSafetyDesktop.exe
echo.
pause
exit /b 0
