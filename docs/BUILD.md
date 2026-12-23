# Building the Windows executable

`AI-Subtitle-Generator.spec` is the canonical release configuration. The build scripts delegate to it instead of maintaining a second set of PyInstaller options.

## Prerequisites

- Python 3.11 or newer
- Runtime and build dependencies from `requirements-dev.txt`
- The approved FFmpeg executable at `vendor\ffmpeg\bin\ffmpeg.exe`
- License files matching that exact FFmpeg build

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\build_exe.ps1
```

The executable is written to:

```text
dist\AI-Subtitle-Generator.exe
```

`build_exe_fix.ps1` remains only as a backward-compatible wrapper around `build_exe.ps1`.

## What the spec includes

- `app.py`, `subtitle_core.py`, Whisper, Torch, TkinterDnD, and required Python modules
- `vendor\ffmpeg\bin\ffmpeg.exe`
- Project and FFmpeg license/readme files

The build stops when the bundled FFmpeg executable is absent because Whisper requires FFmpeg for every file-path input.

## Verification before release

1. Run `.\venv\Scripts\python.exe -m unittest discover -s tests -v`.
   Also run `.\venv\Scripts\python.exe scripts/smoke_runtime.py` to check installed dependencies and
   real FFmpeg decoding without loading a model.
2. Build from a clean checkout after supplying the verified FFmpeg binary.
3. Launch the executable on a clean Windows 10/11 machine without system FFmpeg.
4. Process one small WAV and one MP4 file.
5. Verify SRT, TXT, full transcript, overwrite confirmation, and model-download messaging.
   Test both a cached model and first-use download in the windowed executable;
   neither should require standard output or standard error to be available.
6. Confirm the bundled FFmpeg notices match the actual binary.
7. Generate and publish a SHA-256 checksum for the executable.

Model downloads and actual transcription are explicit manual tests; the unit suite does not perform them.

## Microsoft Store package

`store\build_msix.ps1` builds the MSIX package from the same spec. See [`store/README.md`](../store/README.md).
