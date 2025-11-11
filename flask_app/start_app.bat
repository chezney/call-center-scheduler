@echo off
REM Teleperformance Scheduling Optimization Web Application
REM Windows Startup Script

echo ============================================================
echo Teleperformance Scheduling Optimization Web Application
echo ============================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Check if we're in the correct directory
if not exist "app.py" (
    echo ERROR: app.py not found
    echo Please run this script from the flask_app directory
    pause
    exit /b 1
)

REM Install dependencies if requirements.txt exists
if exist "requirements.txt" (
    echo Installing/updating dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo WARNING: Some dependencies may not have installed correctly
        echo The application may still work, but some features might be limited
        echo.
    )
)

REM Create uploads directory if it doesn't exist
if not exist "uploads" (
    echo Creating uploads directory...
    mkdir uploads
)

REM Set environment variables for development
set FLASK_ENV=development
set FLASK_DEBUG=1

echo.
echo Starting the web application...
echo Open your browser and go to: http://127.0.0.1:5000
echo.
echo Press Ctrl+C to stop the server
echo.

REM Start the application
python run_app.py

echo.
echo Application stopped.
pause