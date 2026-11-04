# Desktop application guide

The desktop application provides the same transcription and subtitle logic as the CLI through the shared `subtitle_core.py` module.

## Requirements

- Python 3.11 or newer for source runs
- Installed dependencies from `requirements.txt`
- FFmpeg in `PATH` or `vendor\ffmpeg\bin\ffmpeg.exe`

For complete installation commands, follow the [Windows setup](../README.md#windows-setup-latest-source).

```powershell
.\venv\Scripts\python.exe app.py
```

Executables built from the current canonical spec include FFmpeg. Check the
requirements of older downloadable releases, which may need system FFmpeg.
Whisper models are not embedded and may download on first use.

## Supported inputs

- Audio: MP3, WAV, M4A, FLAC, OGG, WMA, AAC
- Video: MP4

FFmpeg decodes every supported file-path input.

## Settings

- **AI Model:** `tiny` through `large`; larger models typically use more memory and time.
- **Language:** auto-detect or one of the listed language codes.
- **Subtitle Style:** karaoke (1-2 words), short (2-3), standard (3-5), or reading (5-8).
- **Output Formats:** SRT and/or timestamped TXT. A full transcript is always saved.
- **Terminology:** optional Whisper vocabulary hints and deterministic output corrections.

Select **Terminology → Configure…** to enter names or specialist terms. Use `heard phrase => preferred phrase` for corrections. Values are held in memory for the current app session and are not silently persisted. See [`TERMINOLOGY.md`](TERMINOLOGY.md).

## Output behavior

For `interview.mp3`, output files are written beside the source by default:

```text
interview_subtitle.srt
interview_subtitle.txt
interview_subtitle_full.txt
```

The app asks before replacing existing outputs. Settings are captured before the background worker starts and controls remain disabled until the job finishes.

## Troubleshooting

- **FFmpeg required:** confirm the bundled path or run `ffmpeg -version`.
- **First run is slow:** the selected model may be downloading.
- **Out of memory:** select a smaller model.
- **Drag-and-drop unavailable:** use **Browse Files**.
- **Output already exists:** approve replacement only when intentional.
