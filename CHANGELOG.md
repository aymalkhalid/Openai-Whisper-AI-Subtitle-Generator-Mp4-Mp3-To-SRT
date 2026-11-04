# Changelog

## Unreleased

### Added

- Shared subtitle processing for the desktop and command-line interfaces.
- Turbo model selection, checkpoint-cache status, and compute-backend reporting.
- Vocabulary hints and phrase corrections for specialist terminology.
- Cached-model benchmark commands with reference-based word error rate and exact
  technical-term counts.
- Runtime checks for real FFmpeg decoding and windowed progress writers.

### Fixed

- Windowed desktop startup supplies missing standard streams for Whisper's model
  download and transcription progress output.
- The Windows launcher prefers the project environment and works from other folders.
- The selected FFmpeg takes precedence over competing PATH entries.
- Phrase corrections preserve surrounding punctuation and can span nearby timed
  segments without crossing long pauses or untimed fallback segments.
- Captions split at speech gaps over one second while retaining word timestamps.
- Chinese/Japanese captions retain spacing from the transcription.
- Timing warnings count overlapping and overlong cues independently.
- Existing subtitle files require explicit overwrite approval, and output names
  retain the input file's complete stem.

### Documentation and distribution

- Added complete Windows clone/ZIP, FFmpeg, virtual-environment, verification,
  launch, and troubleshooting instructions using one consistent Python interpreter.
- The installer reuses the launcher's environment or creates a project-local one.
- Added guidance on preserving technical punctuation and evaluating accuracy.
- Updated sample documentation to match accepted input formats and available files.
- Added Python 3.11/3.14 test and runtime-smoke jobs for Windows.
- Excluded local benchmark output and unrelated deliverables from source commits.
