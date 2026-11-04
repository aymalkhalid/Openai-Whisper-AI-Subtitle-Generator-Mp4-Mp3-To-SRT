# PowerShell scripts

- `install.ps1` validates 64-bit Python 3.11+ and FFmpeg, reuses `venv`/`.venv` or creates `venv`, and installs `requirements.txt` into that environment.
- `activate_venv.ps1` activates the existing local virtual environment.
- `build_exe.ps1` validates build prerequisites and invokes the canonical PyInstaller spec.
- `build_exe_fix.ps1` is a backward-compatible wrapper around `build_exe.ps1`.

Run scripts from the repository root:

```powershell
.\install.ps1
.\build_exe.ps1
```

The scripts do not select a hardcoded user-specific Python path. Release-building details are in [`BUILD.md`](BUILD.md).
