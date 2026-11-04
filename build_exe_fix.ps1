# Backward-compatible wrapper. The canonical build logic lives in build_exe.ps1.

& (Join-Path $PSScriptRoot "build_exe.ps1")
exit $LASTEXITCODE
