@echo off
echo ========================================
echo   ICC Profile Switcher
echo ========================================
echo.
echo Starting application...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

REM Install dependencies if needed
if not exist "icc_switcher\__pycache__" (
    echo Installing dependencies...
    pip install -r requirements.txt
    echo.
)

REM Run the application
python run.py

if errorlevel 1 (
    echo.
    echo Application exited with errors.
    pause
)
