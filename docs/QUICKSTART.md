# Command-line quick start

## Setup

Follow the [Windows setup in the README](../README.md#windows-setup-latest-source)
to install Python, FFmpeg, and the project environment. Run these commands from
the repository root; no environment activation is required.

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe main.py --help
```

## Examples

```powershell
.\venv\Scripts\python.exe main.py samples\test.wav -m tiny
.\venv\Scripts\python.exe main.py video.mp4 -m small -f srt
.\venv\Scripts\python.exe main.py audio.mp3 --language ur --style karaoke
.\venv\Scripts\python.exe main.py interview.mp3 --prompt "Aymal Khalid Khan, GoHighLevel"
.\venv\Scripts\python.exe main.py interview.mp3 --prompt-file examples\vocabulary.txt --corrections examples\corrections.txt
.\venv\Scripts\python.exe main.py audio.mp3 -o output\my_subtitles
```

Whisper uses FFmpeg to decode both audio and video file paths. MP4 does not require a separate pre-conversion step.

## Outputs

For `interview.mp3`, the defaults are:

```text
interview_subtitle.srt
interview_subtitle.txt
interview_subtitle_full.txt
```

The complete input stem is retained. Existing files are protected; pass `--force` only when they should be replaced.

The selected Whisper model may download on first use. No model is downloaded by `--help` or the offline unit tests.

Vocabulary hints influence recognition but do not guarantee output. Correction rules deterministically rewrite complete matching phrases. See [`TERMINOLOGY.md`](TERMINOLOGY.md).
