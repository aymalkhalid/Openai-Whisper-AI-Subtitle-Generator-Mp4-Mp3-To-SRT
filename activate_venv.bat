@echo off
REM Activate Virtual Environment - Easy Launcher
REM Double-click this file to activate the venv!

echo ========================================
echo Activating Virtual Environment...
echo ========================================
echo.

call venv\Scripts\activate.bat

if errorlevel 1 (
    echo.
    echo ERROR: Could not activate virtual environment
    echo Make sure you created it with: python -m venv venv
    pause
    exit /b 1
)

echo.
echo ========================================
echo Virtual Environment Activated!
echo ========================================
echo.
echo You should see (venv) at the start of your prompt
echo.
echo Next steps:
echo   1. Install packages: pip install -r requirements.txt
echo   2. Run the app:      python app.py
echo   3. Build EXE:        powershell -File build_exe.ps1
echo.
echo To deactivate, type: deactivate
echo.

cmd /k
