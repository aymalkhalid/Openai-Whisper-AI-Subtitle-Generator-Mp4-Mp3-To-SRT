# Activate Virtual Environment - PowerShell Version
# Right-click and select "Run with PowerShell"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Activating Virtual Environment..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Activate the virtual environment
& .\venv\Scripts\Activate.ps1

if ($LASTEXITCODE -eq 0) {
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "Virtual Environment Activated!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "You should see (venv) at the start of your prompt" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Install packages: pip install -r requirements.txt" -ForegroundColor White
    Write-Host "  2. Run the app:      python app.py" -ForegroundColor White
    Write-Host "  3. Build EXE:        pyinstaller app.py" -ForegroundColor White
    Write-Host ""
    Write-Host "To deactivate, type: deactivate" -ForegroundColor Yellow
    Write-Host ""
} else {
    Write-Host "ERROR: Could not activate virtual environment" -ForegroundColor Red
    Write-Host "Make sure you created it with: python -m venv venv" -ForegroundColor Yellow
}

# Keep the window open
Read-Host -Prompt "Press Enter to continue"
