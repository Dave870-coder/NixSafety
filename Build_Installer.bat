@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo [NixSafety] Building executable first...
call Build_Exe.bat
if errorlevel 1 exit /b 1

set "ISCC_EXE="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC_EXE=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC_EXE if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC_EXE=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if not defined ISCC_EXE (
  echo [NixSafety] Inno Setup Compiler (ISCC.exe) not found.
  echo [NixSafety] Install Inno Setup 6 from https://jrsoftware.org/isinfo.php
  pause
  exit /b 1
)

echo [NixSafety] Building installer with Inno Setup...
"%ISCC_EXE%" "installer\NixSafetyInstaller.iss"
if errorlevel 1 (
  echo [NixSafety] Installer build failed.
  pause
  exit /b 1
)

echo [NixSafety] Installer created:
echo   %cd%\dist\NixSafetyDesktopInstaller.exe
echo.
pause
exit /b 0
