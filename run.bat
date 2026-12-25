@echo off
title YouTube Automation Agent Setup & Run
echo ===================================================
echo   YoutubeAutoAgent: Setup and Runner Script
echo ===================================================
echo.

:: Check for python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not added to PATH.
    echo Please install Python (3.9 or higher) and try again.
    pause
    exit /b 1
)

:: Create virtual environment if it doesn't exist
if not exist venv (
    echo [INFO] Creating Python virtual environment (venv)...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

:: Activate virtual environment and install requirements
echo [INFO] Activating virtual environment...
call venv\Scripts\activate

echo [INFO] Upgrading pip...
python -m pip install --upgrade pip

echo [INFO] Installing required libraries (this may take a minute)...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)

:: Create data folders just in case
if not exist data (
    mkdir data
)
if not exist data\videos (
    mkdir data\videos
)

echo.
echo ===================================================
echo   Setup Successful! Starting Server...
echo   Dashboard will open in your browser shortly.
echo ===================================================
echo.

:: Open default browser to localhost:8000 after 2 seconds
start /b cmd /c "timeout /t 3 >nul && start http://localhost:8000"

:: Start Uvicorn backend server
uvicorn backend.app:app --host 0.0.0.0 --port 8000

pause
