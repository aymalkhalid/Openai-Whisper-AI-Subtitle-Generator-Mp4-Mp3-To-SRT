# Desktop-app quick start

Complete the [Windows setup](../README.md#windows-setup-latest-source), then run
this command from the project folder or double-click `run_app.bat`:

```powershell
.\venv\Scripts\python.exe app.py
```

1. Drag in or browse to a supported audio or MP4 file.
2. Choose a model, language, caption style, and output formats.
3. Optional: open **Terminology → Configure…** to enter vocabulary hints and correction rules.
4. Click **Generate Subtitles**.
5. Allow a model download if its checkpoint is missing; cached checkpoints are reused.
6. Approve overwrite only when existing outputs should be replaced.

FFmpeg must be installed in `PATH` or available at `vendor\ffmpeg\bin\ffmpeg.exe`. Whisper uses it for audio and video decoding.

For `audio.mp3`, outputs use `audio_subtitle.srt`, `audio_subtitle.txt`, and `audio_subtitle_full.txt`.

If drag-and-drop is unavailable, use **Browse Files**. The app remains responsive while transcription runs, but closing it during processing can interrupt the job.

Terminology values are retained only for the current app session. See [`TERMINOLOGY.md`](TERMINOLOGY.md).
