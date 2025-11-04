@echo off
REM AI Subtitle Generator Launcher
REM Double-click this file to run the app!

echo ========================================
echo AI Subtitle Generator
echo ========================================
echo.

python app.py

if errorlevel 1 (
    echo.
    echo Error: Could not start the application
    echo Make sure Python is installed and packages are installed
    echo Run: pip install -r requirements.txt
    pause
)
