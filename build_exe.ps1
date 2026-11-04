# Build a release executable from the single PyInstaller spec.

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "AI Subtitle Generator - Release Builder" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$venvPython = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    $pythonExecutable = $venvPython
} else {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $pythonCommand) {
        Write-Host "ERROR: Python was not found." -ForegroundColor Red
        exit 1
    }
    $pythonExecutable = $pythonCommand.Source
}

Write-Host "Using Python: $pythonExecutable" -ForegroundColor Yellow
& $pythonExecutable -c "import PyInstaller" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: PyInstaller is not installed." -ForegroundColor Red
    Write-Host "Run: $pythonExecutable -m pip install -r requirements-dev.txt" -ForegroundColor Yellow
    exit 1
}

$ffmpegPath = Join-Path $PSScriptRoot "vendor\ffmpeg\bin\ffmpeg.exe"
if (-not (Test-Path $ffmpegPath -PathType Leaf)) {
    Write-Host "ERROR: Release FFmpeg is missing: $ffmpegPath" -ForegroundColor Red
    Write-Host "See vendor\ffmpeg\README.md before building." -ForegroundColor Yellow
    exit 1
}

Write-Host "Bundling FFmpeg: $ffmpegPath" -ForegroundColor Green
Push-Location $PSScriptRoot
try {
    & $pythonExecutable -m PyInstaller "AI-Subtitle-Generator.spec" --clean
    $buildExitCode = $LASTEXITCODE
} finally {
    Pop-Location
}

if ($buildExitCode -ne 0) {
    Write-Host "BUILD FAILED" -ForegroundColor Red
    exit $buildExitCode
}

Write-Host "BUILD SUCCESSFUL" -ForegroundColor Green
Write-Host "Output: $PSScriptRoot\dist\AI-Subtitle-Generator.exe" -ForegroundColor Cyan
