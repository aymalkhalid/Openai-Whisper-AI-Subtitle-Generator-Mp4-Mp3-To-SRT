# Build EXE with Specific Python (Avoiding LM Studio)

# Find your Python installation
Get-Command python | Select-Object -ExpandProperty Source

# Use the FULL path to avoid virtual environments
# Replace with YOUR actual Python path (use environment variables)
# Example: $env:LOCALAPPDATA\Python\Python313\Scripts\pyinstaller.exe

# Method 1: Use environment variable (recommended - no hardcoded paths)
$pyinstallerPath = Join-Path $env:LOCALAPPDATA "Python\Python313\Scripts\pyinstaller.exe"
if (Test-Path $pyinstallerPath) {
    & $pyinstallerPath `
        --name="AI-Subtitle-Generator" `
        --onefile `
        --windowed `
        --hidden-import=whisper `
        --hidden-import=tkinterdnd2 `
        app.py
} else {
    Write-Host "PyInstaller not found at expected path. Using python -m PyInstaller instead."
    python -m PyInstaller --name="AI-Subtitle-Generator" --onefile --windowed --hidden-import=whisper --hidden-import=tkinterdnd2 app.py
}

# Method 2: Use python -m PyInstaller (uses current Python - recommended)
# python -m PyInstaller --name="AI-Subtitle-Generator" --onefile --windowed --hidden-import=whisper --hidden-import=tkinterdnd2 app.py
