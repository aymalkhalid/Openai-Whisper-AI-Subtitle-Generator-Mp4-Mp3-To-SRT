# Install runtime dependencies into the same environment used by run_app.bat.

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$venvPython = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
$dotVenvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (Test-Path $venvPython -PathType Leaf) {
    $pythonExecutable = $venvPython
} elseif (Test-Path $dotVenvPython -PathType Leaf) {
    $pythonExecutable = $dotVenvPython
} else {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $pythonCommand) {
        Write-Host "ERROR: Python was not found." -ForegroundColor Red
        Write-Host "Install 64-bit Python 3.14, or follow README.md to create venv first." -ForegroundColor Yellow
        exit 1
    }
    $pythonExecutable = $pythonCommand.Source
}

& $pythonExecutable -c "import struct, sys; raise SystemExit(0 if sys.version_info >= (3, 11) and struct.calcsize('P') == 8 else 1)"
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: 64-bit Python 3.11 or newer is required. Python 3.14 is recommended." -ForegroundColor Red
    exit 1
}

$bundledFFmpeg = Join-Path $PSScriptRoot "vendor\ffmpeg\bin\ffmpeg.exe"
$systemFFmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
if ((-not (Test-Path $bundledFFmpeg -PathType Leaf)) -and (-not $systemFFmpeg)) {
    Write-Host "ERROR: FFmpeg was not found in vendor\ffmpeg\bin or PATH." -ForegroundColor Red
    Write-Host "See vendor\ffmpeg\README.md." -ForegroundColor Yellow
    exit 1
}

if ($pythonExecutable -ne $venvPython -and $pythonExecutable -ne $dotVenvPython) {
    & $pythonExecutable -m venv (Join-Path $PSScriptRoot "venv")
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Could not create the project virtual environment." -ForegroundColor Red
        exit $LASTEXITCODE
    }
    $pythonExecutable = $venvPython
}

Write-Host "Using Python: $pythonExecutable" -ForegroundColor Green
& $pythonExecutable -m pip install -r (Join-Path $PSScriptRoot "requirements.txt")
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Dependency installation failed." -ForegroundColor Red
    exit $LASTEXITCODE
}

Write-Host "Installation complete. Double-click run_app.bat to start the app." -ForegroundColor Green
