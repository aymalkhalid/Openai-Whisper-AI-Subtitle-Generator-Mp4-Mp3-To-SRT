# GitHub release checklist

## 1. Prepare

- Review `git status` and exclude unrelated or private files.
- Confirm the tracked sample media is licensed and safe to publish.
- Verify the FFmpeg binary source, checksum, configuration, and distribution obligations.
- Run the offline unit suite.

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 2. Build and manually verify

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\build_exe.ps1
```

Test `dist\AI-Subtitle-Generator.exe` on a clean Windows machine without Python or system FFmpeg. Confirm WAV and MP4 decoding, model-download messaging, output generation, and overwrite confirmation.

The packaged executable launches the desktop app. The Python CLI remains `python main.py ...`; it is not exposed through this windowed executable.

## 3. Create integrity metadata

```powershell
Get-FileHash .\dist\AI-Subtitle-Generator.exe -Algorithm SHA256
```

Record the checksum in the release notes or a `SHA256SUMS.txt` asset.

## 4. Publish

1. Create a version tag such as `v1.1.0`.
2. Describe user-visible changes and known limitations.
3. Attach the executable and checksum.
4. State that the Whisper model may download on first use.
5. Include the applicable project and FFmpeg notices.

Do not describe a release as verified until it has passed the clean-machine test.
