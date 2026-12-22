# Terminology and vocabulary

The application provides two separate controls for specialist language.

## Vocabulary hints

Hints are passed to Whisper as its `initial_prompt`. They make names, brands, abbreviations, and technical terms more likely, but they do not guarantee the final spelling.

Example:

```text
Aymal Khalid Khan, GoHighLevel, Twilio, OpenAI Whisper
```

The app normalizes whitespace and limits hints to 1,000 characters. Whisper itself reads only about 220 tokens (word pieces), which a list of brand names can reach at roughly 550 characters. The dialog counts tokens as you type and warns before saving hints that are too long; the CLI prints the same warning. **Apply vocabulary hints to every decoding window** maps to Whisper's `carry_initial_prompt`; leave it disabled unless a long recording repeatedly uses the same terminology.

CLI usage:

```powershell
.\venv\Scripts\python.exe main.py interview.mp3 --prompt "Aymal Khalid Khan, GoHighLevel"
.\venv\Scripts\python.exe main.py interview.mp3 --prompt-file examples\vocabulary.txt --carry-prompt
```

`--prompt` and `--prompt-file` are mutually exclusive. Prompt files must be UTF-8.

## Phrase corrections

Corrections rewrite output deterministically after transcription. They apply to SRT, timestamped TXT, and the full transcript.

```text
# heard phrase => preferred phrase
a mall khalid khan => Aymal Khalid Khan
go high level => GoHighLevel
open ai => OpenAI
```

Rules are:

- Case-insensitive
- Phrase-aware, so `open ai` does not match inside a larger word
- Longest-match-first
- Non-cascading, so replacement text is not processed again
- Applied before short-caption regrouping when word timestamps are available
- Tolerant of hyphens between words, so `open ai` also matches `open-AI`
- Tolerant of commas and inner full stops in spelled-out names, meaning phrases
  with at least two single-character words: `n is n` also matches `N, is N`, and
  `n 8 n` also matches `N.8.N`. Other phrases do not match across a comma
- Otherwise matched literally, retaining punctuation outside the source phrase
- Able to span adjacent timed segments, with pauses over one second and untimed
  fallback segments acting as barriers

Full transcripts use the same timed correction rules when the supplied word data
faithfully represents the transcript. If external timing data is incomplete or
differs from the transcript, the full transcript keeps its original words and
uses text-only corrections instead.

Correction files must be UTF-8 and may contain up to 200 rules. Duplicate source phrases are rejected case-insensitively.

CLI usage:

```powershell
.\venv\Scripts\python.exe main.py interview.mp3 --corrections examples\corrections.txt
```

## Desktop behavior

Open **Terminology → Configure…**, enter hints and rules, then select **Save**. The summary on the main screen shows whether terminology is active.

**Save** also stores the hints, the every-window setting, and the rules (including comments) for the next time the app opens:

```text
%APPDATA%\AI Subtitle Generator\terminology.json
```

This is a plain-text file in your Windows profile, outside the project folder. It stays on the machine, but anyone with access to your account can read it. To remove saved terminology, clear both boxes and select **Save**, or delete the file. If the file cannot be read, the app says so at startup and leaves it unchanged until you save again.

The CLI does not read this file; pass `--prompt-file` and `--corrections` instead.
