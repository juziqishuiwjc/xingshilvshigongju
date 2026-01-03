@echo off
REM Criminal Defense Workstation - Startup Script
echo ======================================
echo Criminal Defense Workstation
echo ======================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python not found
    echo Please install Python 3.8+
    pause
    exit /b 1
)

echo Python OK
echo.

REM Check dependencies
echo Checking dependencies...
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    echo.
    pip install -r requirements.txt
    if errorlevel 1 (
        echo Installation failed
        pause
        exit /b 1
    )
    echo Dependencies installed
    echo.
) else (
    echo Dependencies OK
    echo.
)

REM Start backend
echo Starting backend server...
echo.
echo Backend API: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo Open frontend/index.html in your browser
echo Press Ctrl+C to stop
echo.

cd backend
python app.py

pause
