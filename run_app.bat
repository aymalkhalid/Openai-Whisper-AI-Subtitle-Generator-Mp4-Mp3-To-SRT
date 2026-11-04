@echo off
setlocal
REM AI Subtitle Generator Launcher
REM Double-click this file to run the app!
pushd "%~dp0"
if errorlevel 1 exit /b 1

echo ========================================
echo AI Subtitle Generator
echo ========================================
echo.

REM Prefer the repository environment; fall back to Python from PATH.
set "PYTHON_EXECUTABLE=python"
if exist "%~dp0.venv\Scripts\python.exe" set "PYTHON_EXECUTABLE=%~dp0.venv\Scripts\python.exe"
if exist "%~dp0venv\Scripts\python.exe" set "PYTHON_EXECUTABLE=%~dp0venv\Scripts\python.exe"
"%PYTHON_EXECUTABLE%" "%~dp0app.py"
set "APP_EXIT_CODE=%ERRORLEVEL%"

if not "%APP_EXIT_CODE%"=="0" (
    echo.
    echo Error: Could not start the application
    echo Make sure Python is installed and packages are installed
    echo Run: "%PYTHON_EXECUTABLE%" -m pip install -r requirements.txt
    pause
)
popd
exit /b %APP_EXIT_CODE%
