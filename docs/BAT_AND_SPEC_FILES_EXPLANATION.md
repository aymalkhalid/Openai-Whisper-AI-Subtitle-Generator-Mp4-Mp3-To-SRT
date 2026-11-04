# Batch launcher and PyInstaller spec

## `run_app.bat`

This launcher starts `app.py` from the project folder, preferring `venv`, then
`.venv`, then PATH Python. It retains the application's exit code and displays
an error message if startup fails. Use the [README setup](../README.md#windows-setup-latest-source)
to install dependencies into the same environment.

## `activate_venv.bat`

This activates the repository's existing `venv` from Command Prompt.

## `AI-Subtitle-Generator.spec`

This is the single source of truth for the packaged Windows GUI executable. It includes Python dependencies, the required bundled FFmpeg executable, and the project/FFmpeg notice files.

Build it through:

```powershell
.\build_exe.ps1
```

See [`BUILD.md`](BUILD.md) for prerequisites and release verification.
