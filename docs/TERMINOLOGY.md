# Terminology and vocabulary

The application provides two separate controls for specialist language.

## Vocabulary hints

Hints are passed to Whisper as its `initial_prompt`. They make names, brands, abbreviations, and technical terms more likely, but they do not guarantee the final spelling.

Example:

```text
Aymal Khalid Khan, GoHighLevel, Twilio, OpenAI Whisper
```

The app normalizes whitespace and limits hints to 1,000 characters. **Apply vocabulary hints to every decoding window** maps to Whisper's `carry_initial_prompt`; leave it disabled unless a long recording repeatedly uses the same terminology.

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
- Matched literally, retaining punctuation outside the source phrase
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

The values are retained in memory only for the current application session. This avoids silently writing potentially sensitive client or project terminology to disk.
