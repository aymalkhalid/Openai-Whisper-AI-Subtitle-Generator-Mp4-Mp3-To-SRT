# Bundled FFmpeg

Place the Windows FFmpeg executable here before creating a release build:

```text
vendor/ffmpeg/bin/ffmpeg.exe
```

The application checks this bundled path first, then falls back to `ffmpeg` in PATH for development runs.

Do not commit downloaded FFmpeg binaries without first confirming the selected build's license terms. Release packages that include FFmpeg should also include the matching FFmpeg license notices.
