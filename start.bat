@echo off
where pythonw >nul 2>nul
if errorlevel 1 (
  echo Python is required. Install it from https://www.python.org/downloads/
  echo and check "Add python.exe to PATH" during setup.
  pause
  exit /b 1
)
start "" pythonw "%~dp0roy.py"
