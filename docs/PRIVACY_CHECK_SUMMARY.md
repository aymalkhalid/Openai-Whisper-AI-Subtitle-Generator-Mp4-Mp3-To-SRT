# Privacy and release-data checklist

## Application behavior

- Transcription runs locally after the selected Whisper model is available.
- No OpenAI API key is used.
- First use of a model may download model data from Whisper's configured model host.
- Saved vocabulary hints and correction rules are stored as plain text in `%APPDATA%\AI Subtitle Generator\terminology.json` on the local machine.
- Media paths and transcript outputs remain on the local machine unless the user shares them separately.

## Repository checks before publishing

1. Review every tracked file with `git status` and `git ls-files`.
2. Inspect any media present under `samples\` for private speech or identifying metadata.
3. Confirm permission to redistribute all sample media and generated transcripts.
4. Keep unrelated `deliverables\` material out of application commits.
5. Verify that no model-cache, build, or local virtual-environment files are staged.
6. Verify the FFmpeg notices against the exact release binary.

The `samples/` exceptions in `.gitignore` intentionally allow sample audio, video, and transcripts to be committed. They must therefore be reviewed manually rather than assumed ignored.
