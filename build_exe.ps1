# Build Script for AI Subtitle Generator EXE
# This script builds a standalone executable from app.py

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "AI Subtitle Generator - EXE Builder" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if PyInstaller is installed
Write-Host "Checking PyInstaller installation..." -ForegroundColor Yellow
python -c "import PyInstaller" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: PyInstaller not found. Installing..." -ForegroundColor Red
    pip install pyinstaller
}

Write-Host "✓ PyInstaller found" -ForegroundColor Green
Write-Host ""

# Build the EXE
Write-Host "Building executable file..." -ForegroundColor Yellow
Write-Host "This may take several minutes..." -ForegroundColor Yellow
Write-Host ""

pyinstaller --name="AI-Subtitle-Generator" `
    --onefile `
    --windowed `
    --icon=NONE `
    --add-data="README.md;." `
    --hidden-import=whisper `
    --hidden-import=tkinterdnd2 `
    --hidden-import=torch `
    --hidden-import=torchaudio `
    --hidden-import=numpy `
    --hidden-import=tiktoken `
    --collect-all=whisper `
    --collect-all=torch `
    --collect-all=tkinterdnd2 `
    app.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "✓ BUILD SUCCESSFUL!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Your executable is located at:" -ForegroundColor Cyan
    Write-Host "  dist\AI-Subtitle-Generator.exe" -ForegroundColor White
    Write-Host ""
    Write-Host "File size may be large (~500MB-1GB) due to AI model dependencies." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "To run: Double-click the EXE file!" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "✗ BUILD FAILED!" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "Check the error messages above." -ForegroundColor Yellow
}
