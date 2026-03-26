@echo off
REM NixSafety Enhanced Launcher for Windows
REM This batch file provides robust startup with environment setup

setlocal enabledelayedexpansion

title NixSafety Emergency Alert System

REM Set environment variables
set PYTHONIOENCODING=utf-8
set PYTHONUNBUFFERED=1

REM Change to script directory
cd /d "%~dp0"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo [X] Python is not installed or not in PATH
    echo Please install Python 3.9+ from https://www.python.org/
    echo Make sure to check "Add Python to PATH" during installation
    echo.
    pause
    exit /b 1
)

REM Activate virtual environment if it exists
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
    echo [+] Virtual environment activated
) else (
    echo [-] Virtual environment not found at .venv
    echo     To create: python -m venv .venv
)

REM Install/update dependencies silently
echo [*] Checking dependencies...
pip install -q --upgrade pip setuptools wheel 2>nul
pip install -q -r requirements.txt 2>nul

REM Launch the application
echo [+] Starting NixSafety Emergency Alert System...
echo.

python app.py

REM If app exits with error, show message
if errorlevel 1 (
    echo.
    echo [!] Application exited with error
    echo Check the console output above for details
    pause
    exit /b 1
)

exit /b 0
