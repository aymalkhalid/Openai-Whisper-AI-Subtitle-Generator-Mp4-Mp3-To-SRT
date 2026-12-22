"""Command-line entry point for the AI Subtitle Generator."""

import argparse
import sys

from subtitle_core import (
    LANGUAGE_CODES,
    MAX_HINT_TOKENS,
    MODEL_DOWNLOAD_NOTICE,
    MODEL_NAMES,
    SUBTITLE_STYLES,
    clean_srt_subtitle_text,
    configure_ffmpeg_environment,
    count_hint_tokens,
    create_word_segments,
    find_existing_outputs,
    find_ffmpeg_executable,
    format_timestamp,
    generate_output_filename,
    generate_plain_text_subtitles,
    generate_srt_subtitles,
    get_model_cache_info,
    get_subtitle_style_limits,
    load_correction_rules,
    load_initial_prompt_file,
    load_whisper_model,
    normalize_initial_prompt,
    save_subtitles,
    transcribe_file,
    validate_input_file,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "AI Subtitle Generator - Convert supported audio/video files to subtitles "
            "using local Whisper inference"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py audio.mp3
  python main.py video.mp4 -m small -f srt
  python main.py audio.mp3 -o output/my_subtitles -m medium
  python main.py audio.mp3 --language ur --style karaoke
  python main.py interview.mp3 --prompt "Aymal Khalid Khan, GoHighLevel"
  python main.py interview.mp3 --prompt-file vocabulary.txt --corrections corrections.txt
  python main.py audio.mp3 --force
        """,
    )
    parser.add_argument("audio_file", help="Path to a supported audio or MP4 file")
    parser.add_argument(
        "-m",
        "--model",
        choices=MODEL_NAMES,
        default="base",
        help="Whisper model size (default: base)",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=("srt", "txt", "both"),
        default="both",
        help="Output format (default: both)",
    )
    parser.add_argument(
        "--style",
        choices=tuple(SUBTITLE_STYLES),
        default="karaoke",
        help="Caption word-count style (default: karaoke)",
    )
    parser.add_argument(
        "-l",
        "--language",
        choices=("auto", *LANGUAGE_CODES),
        default="auto",
        help="Spoken language code, or auto for detection (default: auto)",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Output base path without an extension (default: beside the input)",
    )
    prompt_group = parser.add_mutually_exclusive_group()
    prompt_group.add_argument(
        "--prompt",
        help="Vocabulary, proper nouns, or context to help Whisper",
    )
    prompt_group.add_argument(
        "--prompt-file",
        help="UTF-8 text file containing Whisper vocabulary/context guidance",
    )
    parser.add_argument(
        "--carry-prompt",
        action="store_true",
        help="Apply the initial prompt to every internal decoding window",
    )
    parser.add_argument(
        "--corrections",
        "--corrections-file",
        dest="corrections_file",
        help="UTF-8 phrase corrections file using: heard phrase => preferred phrase",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite output files that already exist",
    )
    parser.add_argument(
        "--keep-srt-punctuation",
        action="store_true",
        help="Keep Whisper punctuation in SRT caption text",
    )
    return parser


def resolve_terminology(args):
    """Validate CLI terminology options before loading a Whisper model."""
    if args.prompt_file:
        initial_prompt = load_initial_prompt_file(args.prompt_file)
    else:
        initial_prompt = normalize_initial_prompt(args.prompt)

    if args.carry_prompt and not initial_prompt:
        raise ValueError("--carry-prompt requires --prompt or --prompt-file")

    hint_tokens = count_hint_tokens(initial_prompt)
    if hint_tokens is not None and hint_tokens > MAX_HINT_TOKENS:
        print(
            f"WARNING: Vocabulary hints use {hint_tokens} tokens, but Whisper can use only "
            f"{MAX_HINT_TOKENS}. Shorten them, or some or all will be ignored.",
            file=sys.stderr,
        )

    corrections = (
        load_correction_rules(args.corrections_file)
        if args.corrections_file
        else ()
    )
    return initial_prompt, corrections


def run(args) -> list:
    """Execute one CLI transcription and return the saved output paths."""
    input_path = validate_input_file(args.audio_file)
    initial_prompt, corrections = resolve_terminology(args)
    ffmpeg_path = configure_ffmpeg_environment()
    output_base = args.output or generate_output_filename(input_path)

    existing_outputs = find_existing_outputs(output_base, args.format)
    if existing_outputs and not args.force:
        existing_list = "\n  ".join(str(path) for path in existing_outputs)
        raise FileExistsError(
            "Refusing to overwrite existing output files:\n"
            f"  {existing_list}\n"
            "Use --force to replace them."
        )

    print(f"Using FFmpeg: {ffmpeg_path}")
    print(f"Loading Whisper model: {args.model}")
    cache_info = get_model_cache_info(args.model)
    if cache_info.is_available:
        print(f"Model cache: using {cache_info.path}")
    else:
        print(f"Model cache: {cache_info.state}; download required")
        print(MODEL_DOWNLOAD_NOTICE)
    model = load_whisper_model(args.model)

    print(f"Transcribing: {input_path.name}")
    result = transcribe_file(
        model,
        input_path,
        args.language,
        verbose=True,
        ffmpeg_path=ffmpeg_path,
        initial_prompt=initial_prompt,
        carry_initial_prompt=args.carry_prompt,
    )
    return save_subtitles(
        result,
        output_base,
        args.format,
        args.style,
        overwrite=args.force,
        corrections=corrections,
        strip_srt_punctuation=not args.keep_srt_punctuation,
    )


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        saved_paths = run(args)
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    for saved_path in saved_paths:
        print(f"SUCCESS: Saved {saved_path}")
    print("SUCCESS: Subtitle generation completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
