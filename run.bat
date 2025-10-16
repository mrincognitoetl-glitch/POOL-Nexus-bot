@echo off
setlocal
cd /d %~dp0

where powershell >nul 2>nul
if errorlevel 1 (
  echo PowerShell is required.
  pause
  exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_and_run.ps1"

endlocal
