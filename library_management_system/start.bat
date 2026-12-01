@echo off
cd /d "%~dp0"
echo ========================================
echo      Library Management System
echo ========================================
python --version >nul 2>&1
if errorlevel 1 (
  echo Python is not installed or not available in PATH.
  echo Install Python 3.10 or newer from https://www.python.org/downloads/
  echo During installation, select Add Python to PATH.
  pause
  exit /b 1
)
if not exist .venv (
  echo Creating local virtual environment...
  python -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. Check internet connection and try again.
  pause
  exit /b 1
)
start "Library Management System" http://127.0.0.1:5000
python app.py
pause
