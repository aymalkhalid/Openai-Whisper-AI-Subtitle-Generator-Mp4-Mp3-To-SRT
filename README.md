# AI Subtitle Generator

Windows-friendly desktop and command-line subtitle generation using OpenAI Whisper. Audio stays local during transcription; the selected Whisper model may be downloaded on first use and is then read from the local cache.

**[Get it free from the Microsoft Store](https://apps.microsoft.com/detail/9NZC73RN4DSZ)**, where the app is called **Whisper AI Subtitle Generator**. It is the same app as in this repository, and you do not need Python or a separate FFmpeg installation.

## Features

- Tkinter desktop app with browse and drag-and-drop support
- Command-line interface for repeatable workflows
- MP3, WAV, M4A, FLAC, OGG, WMA, AAC, and MP4 input
- Whisper models: `tiny`, `base`, `small`, `medium`, `turbo`, and `large`
- Language auto-detection or manual language selection
- Optional vocabulary/context hints for names, brands, and technical terms
- Phrase-aware correction rules applied to every text output
- Karaoke, short, standard, and reading caption styles
- SRT, timestamped TXT, and full-transcript output
- Bundled-FFmpeg support in the Windows executable
- Existing outputs are protected unless overwrite is explicitly approved

## How it works

`Audio/video → FFmpeg decoding → local Whisper transcription → terminology corrections → timed captions and transcript files`

The desktop app and CLI share the same processing code in `subtitle_core.py`.
No OpenAI API key or paid API subscription is required. Model checkpoints are
downloaded separately from the application when first selected.

## Windows setup: latest source

Use these steps to install the current code from this repository. The commands
use the virtual environment directly, so activating it or changing PowerShell's
execution policy is unnecessary.

### 1. Install prerequisites

- **64-bit Python 3.14**, available from [Python for Windows](https://www.python.org/downloads/windows/). Python 3.11 is also covered by the test workflow. The pinned dependencies require Python 3.11 or newer; use 3.14 for the setup below.
- [Git for Windows](https://git-scm.com/downloads/win), if using the clone command. Alternatively, [download the source ZIP](https://github.com/aymalkhalid/Openai-Whisper-AI-Subtitle-Generator-Mp4-Mp3-To-SRT/archive/refs/heads/main.zip), extract it, and open PowerShell in the extracted project folder.
- **FFmpeg**, used to decode both audio and video. With Windows Package Manager:

```powershell
winget install --id Gyan.FFmpeg --exact --source winget
```

Close and reopen PowerShell after installing FFmpeg, then check:

```powershell
py -3.14 --version
ffmpeg -version
```

If `winget` is unavailable, use an installation option linked from
[FFmpeg's download page](https://ffmpeg.org/download.html#build-windows), add its
`bin` folder to PATH, and reopen PowerShell. As an alternative to PATH, place
`ffmpeg.exe` at `vendor\ffmpeg\bin\ffmpeg.exe` inside the project.
The source ZIP and Git checkout do **not** include this binary.

### 2. Get the project

```powershell
git clone https://github.com/aymalkhalid/Openai-Whisper-AI-Subtitle-Generator-Mp4-Mp3-To-SRT.git
cd Openai-Whisper-AI-Subtitle-Generator-Mp4-Mp3-To-SRT
```

Skip the clone command if you downloaded the ZIP. Run the remaining commands in
the project folder, where `app.py` and `requirements.txt` are located.

### 3. Create the environment and install dependencies

```powershell
py -3.14 -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

If using Python 3.11, replace `py -3.14` with `py -3.11` in the environment-creation
command. Dependency downloads include PyTorch and can take time and disk space.

### 4. Verify installation and start the app

```powershell
.\venv\Scripts\python.exe -m pip check
.\venv\Scripts\python.exe scripts\smoke_runtime.py
.\venv\Scripts\python.exe app.py
```

The smoke check imports the installed dependencies and decodes a short generated
WAV without loading or downloading a Whisper model. You can also double-click
`run_app.bat`; it selects the project environment automatically.

`install.ps1` is an optional setup helper: it reuses `venv` (or `.venv`) and creates
`venv` if neither exists, then installs the runtime requirements there. The manual
commands above are sufficient even when PowerShell script execution is restricted.

## Install on Windows

### Microsoft Store (recommended)

Install [Whisper AI Subtitle Generator](https://apps.microsoft.com/detail/9NZC73RN4DSZ)
from the Microsoft Store. This is the packaged version of the app in this
repository, signed by Microsoft and with FFmpeg included.

### Executable downloads

Prebuilt Windows downloads are also listed on the [Releases page](https://github.com/aymalkhalid/Openai-Whisper-AI-Subtitle-Generator-Mp4-Mp3-To-SRT/releases).
An executable contains the code from its tagged release; follow the source setup
above for newer changes on `main`. Read that release's requirements: older
executables may require system FFmpeg, while the current build configuration
bundles it. Python and pip are unnecessary for a packaged executable. Whisper
models may still download on first use.

## Desktop app

```powershell
.\venv\Scripts\python.exe app.py
```

1. Select or drag in a supported media file.
2. Choose the model, language, subtitle style, and output formats.
3. Click **Generate Subtitles**.
4. Allow the first-use model download if its checkpoint is missing. Internet access is needed for that download; later transcriptions reuse the local cache.
5. Approve replacement only when existing output files should be overwritten.

## Command line

Use the same environment as the desktop app. These paths are examples; supply a
media file that exists on your machine. Put paths containing spaces in quotes.

```powershell
.\venv\Scripts\python.exe main.py "C:\Media\My recording.mp4"
.\venv\Scripts\python.exe main.py audio.mp3 -m small -f srt
.\venv\Scripts\python.exe main.py audio.mp3 --language ur --style karaoke
.\venv\Scripts\python.exe main.py interview.mp3 --prompt "Python, OpenAI, API"
.\venv\Scripts\python.exe main.py interview.mp3 --prompt-file examples\vocabulary.txt --corrections examples\corrections.txt
.\venv\Scripts\python.exe main.py tutorial.mp4 --language en --keep-srt-punctuation
.\venv\Scripts\python.exe main.py audio.mp3 -o output\my_subtitles
.\venv\Scripts\python.exe main.py audio.mp3 --force
```

Important options:

- `-m`, `--model`: Whisper model size
- `-f`, `--format`: `srt`, `txt`, or `both`
- `--style`: `karaoke`, `short`, `standard`, or `reading`
- `-l`, `--language`: `auto` or a supported language code
- `-o`, `--output`: output base path without an extension
- `--prompt`: inline Whisper vocabulary/context guidance
- `--prompt-file`: UTF-8 file containing vocabulary/context guidance
- `--carry-prompt`: apply hints to every internal window for long recordings
- `--corrections`: UTF-8 phrase-correction file
- `--keep-srt-punctuation`: retain Whisper punctuation in SRT caption text
- `--force`: replace existing output files

Run `.\venv\Scripts\python.exe main.py --help` for the complete interface.
The initial settings are `base`, automatic language detection, karaoke captions,
and both output formats.

## Model speed, cache, and AMD GPUs

- The application starts with `base`. Compare `small` or `turbo` on your own recordings when choosing a different speed, memory, and recognition tradeoff; no model guarantees perfect accuracy.
- The desktop app shows the selected model as **loaded in memory**, **cached on disk**, **not downloaded**, or **incomplete**. A cached checkpoint is reused and its integrity is verified by Whisper when loaded.
- The currently loaded model is reused for later jobs that select the same model. When switching models, the old model reference is released before the new checkpoint is loaded to avoid holding both in memory.
- The device label reports the backend Torch will actually use. Having an AMD GPU does not accelerate transcription when the installed Torch build reports CPU-only operation.
- `large` remains available, but the desktop app warns before running it on CPU and recommends `turbo` instead.

## Caption quality controls

Caption styles now apply conservative word-boundary line limits as well as word counts:

- `karaoke`: 1–2 words, one line, up to 24 characters where word boundaries permit
- `short`: 2–3 words, one line, up to 32 characters where word boundaries permit
- `standard`: 3–5 words, up to two lines of 42 characters
- `reading`: 5–8 words, up to two lines of 42 characters

The desktop **Clean punctuation from SRT text** option remains enabled by default. For technical tutorials, clear it (or use `--keep-srt-punctuation`) to preserve terms such as `.NET`, `print()`, and `data[0]`. Caption generation preserves Whisper's word timestamps; it does not stretch or rewrite cue timing. Word groups split when the gap between words exceeds one second so future words do not appear throughout a long pause.

After saving, the desktop app reports overlong lines, invalid or overlapping timing, and cues longer than seven seconds. These are review warnings only, so automated cleanup cannot silently distort speech synchronization.

## Terminology and vocabulary

In the desktop app, select **Configure…** beside **Terminology**.

- Vocabulary hints make Whisper more likely to recognize supplied names and terms, but do not guarantee spelling.
- Correction rules rewrite matching phrases consistently in SRT, timestamped TXT, and full-transcript outputs.
- Corrections use one rule per line: `heard phrase => preferred phrase`.
- Matching is case-insensitive, phrase-aware, longest-first, and non-cascading.
- **Save** stores terminology in your Windows profile and loads it the next time the app opens.

See [docs/TERMINOLOGY.md](docs/TERMINOLOGY.md) and the files under `examples/`.

For measured comparisons on your own recordings, see [docs/ACCURACY.md](docs/ACCURACY.md).
Compare recognition errors and processing time on the same audio before changing
your usual model. A caption layout check does not measure recognition accuracy.

## Output files

The complete input stem is retained. For `audio_one.mp3`, the default outputs are:

```text
audio_one_subtitle.srt
audio_one_subtitle.txt
audio_one_subtitle_full.txt
```

The full transcript is always created. The SRT and timestamped TXT files follow the selected output format.

## Project structure

```text
app.py                      Desktop UI adapter
main.py                     CLI adapter
subtitle_core.py            Shared validation, FFmpeg, caption, and output logic
tests/                      Offline unit and mocked integration tests
examples/                   Vocabulary and correction-rule examples
AI-Subtitle-Generator.spec  Canonical Windows release configuration
vendor/ffmpeg/              FFmpeg binary location and notices
docs/                       Additional user and release guides
```

## Offline tests

These tests do not load a Whisper model or access the network:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

An actual transcription test is separate because it may download a model and can be resource-intensive.

With the runtime dependencies installed, check real FFmpeg decoding without a
Whisper model or network access:

```powershell
.\venv\Scripts\python.exe scripts/smoke_runtime.py
```

The Windows test workflow checks Python 3.11 and 3.14, with separate runtime
dependency/import/decoding jobs. Real transcription and packaged-executable
acceptance remain separate checks.

## Build the Windows executable

Install build dependencies and build from the canonical spec:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\build_exe.ps1
```

Release builds require `vendor\ffmpeg\bin\ffmpeg.exe`. The resulting executable is written to:

```text
dist\AI-Subtitle-Generator.exe
```

The bundled FFmpeg build must be distributed with its applicable notices and obligations. The spec includes `vendor\ffmpeg\LICENSE` and `vendor\ffmpeg\README.md`; verify that these match the exact binary before publishing.

## Notes

- No OpenAI API key is required.
- First use of a model may require an internet connection for its download.
- Larger models use more resources; benchmark your recordings before changing the initial `base` selection.
- SRT caption punctuation cleanup is currently enabled by default.
- Test the packaged executable on a clean Windows machine before publishing it.

## Troubleshooting installation

| Problem | Next step |
|---|---|
| `py` or Python is not found | Install 64-bit Python 3.14, reopen PowerShell, and check `py -3.14 --version`. |
| `No module named whisper` | Install requirements with `.\venv\Scripts\python.exe -m pip install -r requirements.txt`, then launch with that same interpreter. |
| FFmpeg was not found | Reopen PowerShell after installation and run `ffmpeg -version`, or provide the project-local binary described above. |
| `No matching distribution found` | Check that the environment uses 64-bit Python 3.14 or 3.11, upgrade pip in that environment, and retry. |
| First transcription appears slow | Check the model-download status. A missing model must download before transcription; `base` is the initial model. |
| Output files already exist | Choose a different CLI output path or explicitly approve replacement; `--force` replaces CLI outputs. |

When reporting an issue, include the error, Python version, model, and input
format. Keep private recordings and transcripts out of public issues.

## Credits

- OpenAI Whisper
- FFmpeg
