"""
AI Subtitle Generator
Converts audio/video files (MP3, WAV, MP4, etc.) to subtitle text files using OpenAI's Whisper model.
Supports MP4 video files by extracting audio automatically.
"""

import os
import sys
import argparse
from datetime import timedelta
import whisper
import subprocess
import tempfile


LANGUAGE_OPTIONS = {
    "auto": None,
    "en": "en",
    "ur": "ur",
    "hi": "hi",
    "ar": "ar",
    "es": "es",
    "fr": "fr",
    "de": "de",
    "it": "it",
    "pt": "pt",
    "zh": "zh",
    "ja": "ja",
    "ko": "ko",
}


SUBTITLE_STYLES = {
    "karaoke": {"label": "Karaoke (1-2 words)", "min": 1, "max": 2},
    "short": {"label": "Short (2-3 words)", "min": 2, "max": 3},
    "standard": {"label": "Standard (3-5 words)", "min": 3, "max": 5},
    "reading": {"label": "Reading (5-8 words)", "min": 5, "max": 8},
}


SRT_TEXT_PUNCTUATION = '.,!?;:"()[]{}<>'


def clean_srt_subtitle_text(text):
    """Remove punctuation from SRT caption text while leaving timestamps untouched."""
    cleaned_words = [
        word.strip(SRT_TEXT_PUNCTUATION)
        for word in text.split()
    ]
    return ' '.join(word for word in cleaned_words if word)


def extract_audio_from_video(video_path, output_audio_path=None):
    """
    Extract audio from video file (MP4) and convert to MP3 using FFmpeg.

    Args:
        video_path: Path to input video file (MP4)
        output_audio_path: Path for output audio file. If None, creates temp file.

    Returns:
        Path to extracted audio file (MP3)

    Raises:
        Exception: If FFmpeg extraction fails
    """
    if output_audio_path is None:
        # Create temporary file in same directory as video
        video_dir = os.path.dirname(video_path)
        temp_file = tempfile.NamedTemporaryFile(
            suffix='.mp3',
            dir=video_dir if video_dir else None,
            delete=False
        )
        output_audio_path = temp_file.name
        temp_file.close()

    try:
        # Use FFmpeg to extract audio from video
        # -i: input file
        # -vn: disable video (audio only)
        # -acodec libmp3lame: use MP3 codec
        # -ar 16000: sample rate 16kHz (good for speech recognition)
        # -ac 1: mono channel (reduces file size)
        # -y: overwrite output file if exists
        subprocess.run(
            [
                'ffmpeg',
                '-i', video_path,
                '-vn',  # No video
                '-acodec', 'libmp3lame',
                '-ar', '16000',  # Sample rate
                '-ac', '1',  # Mono
                '-y',  # Overwrite output
                output_audio_path
            ],
            check=True,
            stdout=subprocess.DEVNULL,  # Suppress FFmpeg output
            stderr=subprocess.DEVNULL
        )
        return output_audio_path
    except subprocess.CalledProcessError as e:
        raise Exception(f"Failed to extract audio from video: {str(e)}")
    except FileNotFoundError:
        raise Exception("FFmpeg not found. Please install FFmpeg and ensure it's in your system PATH.")


def create_word_segments(segments, max_words_per_segment=2, min_words_per_segment=1):
    """
    Create subtitle segments using word-level timestamps.
    Each segment gets its own timestamp based on first and last word.

    Args:
        segments: Whisper segments with word_timestamps
        max_words_per_segment: Maximum words per segment (default: 2)
        min_words_per_segment: Minimum words per segment (default: 1)

    Returns:
        List of new segments with the requested word count and appropriate timestamps
    """
    new_segments = []

    for segment in segments:
        # Get words from segment
        words = [word for word in segment.get('words', []) if word.get('word', '').strip()]
        if not words:
            # Fallback: if no word timestamps, use segment as-is
            new_segments.append(segment)
            continue

        # Group words into the selected subtitle style
        word_groups = []
        current_group = []

        for word_info in words:
            current_group.append(word_info)

            # Check if we should create a new segment
            if len(current_group) >= max_words_per_segment:
                word_groups.append(current_group)
                current_group = []

        # Handle remaining words (if any)
        if current_group:
            # If the final group is too short, rebalance from the previous group.
            if len(current_group) < min_words_per_segment and word_groups:
                previous_group = word_groups[-1]
                while len(current_group) < min_words_per_segment and len(previous_group) > min_words_per_segment:
                    current_group.insert(0, previous_group.pop())
            word_groups.append(current_group)

        for word_group in word_groups:
            segment_text = ' '.join([w.get('word', '').strip() for w in word_group])
            segment_start = word_group[0].get('start', segment['start'])
            segment_end = word_group[-1].get('end', segment['end'])

            new_segments.append({
                'start': segment_start,
                'end': segment_end,
                'text': segment_text
            })

    return new_segments


def generate_output_filename(input_file_path):
    """
    Generate output filename based on input file.
    Format: first 5 characters of input filename + "_subtitle"

    Example: aymal_khalid_khan.mp3 -> aymal_subtitle

    Args:
        input_file_path: Full path to input audio file

    Returns:
        Full path for output file (without extension)
    """
    # Get directory and filename
    directory = os.path.dirname(input_file_path)
    filename_with_ext = os.path.basename(input_file_path)
    filename_without_ext = os.path.splitext(filename_with_ext)[0]

    # Get first 5 characters (or whole name if shorter)
    prefix = filename_without_ext[:5]

    # Generate output filename
    output_filename = f"{prefix}_subtitle"

    # Combine with directory (same directory as input file)
    if directory:
        output_path = os.path.join(directory, output_filename)
    else:
        output_path = output_filename

    return output_path


def format_timestamp(seconds):
    """Convert seconds to SRT timestamp format (HH:MM:SS,mmm)"""
    td = timedelta(seconds=seconds)
    hours = td.seconds // 3600
    minutes = (td.seconds % 3600) // 60
    secs = td.seconds % 60
    millis = td.microseconds // 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def get_subtitle_style_limits(subtitle_style):
    """Return min/max word settings for the selected subtitle style"""
    return SUBTITLE_STYLES.get(subtitle_style, SUBTITLE_STYLES["karaoke"])


def generate_srt_subtitles(segments, subtitle_style="karaoke"):
    """Generate SRT format subtitles with the selected subtitle style"""
    subtitle_limits = get_subtitle_style_limits(subtitle_style)
    word_segments = create_word_segments(
        segments,
        max_words_per_segment=subtitle_limits["max"],
        min_words_per_segment=subtitle_limits["min"]
    )

    srt_content = []
    for i, segment in enumerate(word_segments, start=1):
        start_time = format_timestamp(segment['start'])
        end_time = format_timestamp(segment['end'])
        text = clean_srt_subtitle_text(segment['text'])

        srt_content.append(f"{i}")
        srt_content.append(f"{start_time} --> {end_time}")
        srt_content.append(text)
        srt_content.append("")  # Empty line between subtitles

    return "\n".join(srt_content)


def generate_plain_text_subtitles(segments, subtitle_style="karaoke"):
    """Generate plain text format with timestamps and the selected subtitle style"""
    subtitle_limits = get_subtitle_style_limits(subtitle_style)
    word_segments = create_word_segments(
        segments,
        max_words_per_segment=subtitle_limits["max"],
        min_words_per_segment=subtitle_limits["min"]
    )

    text_content = []
    for segment in word_segments:
        start_time = format_timestamp(segment['start'])
        end_time = format_timestamp(segment['end'])
        text = segment['text'].strip()

        text_content.append(f"[{start_time} --> {end_time}]")
        text_content.append(text)
        text_content.append("")

    return "\n".join(text_content)


def transcribe_audio(audio_file, model_size="base", language="auto"):
    """
    Transcribe audio file to subtitles using Whisper.
    If input is MP4 video, extracts audio first.

    Args:
        audio_file: Path to the audio/video file (mp3, wav, mp4, etc.)
        model_size: Whisper model size (tiny, base, small, medium, large)
        language: Whisper language code, or auto for detection

    Returns:
        Tuple: (transcription_result, temp_audio_file_path or None)
        temp_audio_file_path is None if input was already audio
    """
    temp_audio_file = None

    # Check if input is MP4 video file
    file_ext = os.path.splitext(audio_file)[1].lower()
    is_video = file_ext == '.mp4'

    # If MP4, extract audio first
    if is_video:
        print(f"Extracting audio from video file: {audio_file}")
        temp_audio_file = extract_audio_from_video(audio_file)
        actual_audio_file = temp_audio_file
        print("Audio extraction completed.")
    else:
        actual_audio_file = audio_file

    print(f"Loading Whisper model: {model_size}")
    model = whisper.load_model(model_size)

    print(f"Transcribing audio file: {os.path.basename(audio_file)}")
    language_code = LANGUAGE_OPTIONS.get(language)
    transcribe_options = {
        "verbose": True,
        "fp16": False,
        "word_timestamps": True
    }
    if language_code:
        transcribe_options["language"] = language_code
    result = model.transcribe(actual_audio_file, **transcribe_options)

    return result, temp_audio_file


def save_subtitles(result, output_base_path, output_format="both", subtitle_style="karaoke"):
    """Save subtitles in the specified format(s)"""
    segments = result['segments']

    if output_format in ["srt", "both"]:
        srt_content = generate_srt_subtitles(segments, subtitle_style)
        srt_file = f"{output_base_path}.srt"
        with open(srt_file, 'w', encoding='utf-8') as f:
            f.write(srt_content)
        print(f"SUCCESS: SRT subtitles saved to: {srt_file}")

    if output_format in ["txt", "both"]:
        txt_content = generate_plain_text_subtitles(segments, subtitle_style)
        txt_file = f"{output_base_path}.txt"
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write(txt_content)
        print(f"SUCCESS: Plain text subtitles saved to: {txt_file}")

    # Also save the full transcription without timestamps
    full_text = result['text'].strip()
    full_text_file = f"{output_base_path}_full.txt"
    with open(full_text_file, 'w', encoding='utf-8') as f:
        f.write(full_text)
    print(f"SUCCESS: Full transcription saved to: {full_text_file}")


def main():
    parser = argparse.ArgumentParser(
        description="AI Subtitle Generator - Convert audio/video files to subtitles (supports MP4)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py audio.mp3
  python main.py video.mp4 -m small -f srt
  python main.py audio.mp3 -o my_subtitles -m medium
  python main.py audio.mp3 --language ur --style karaoke
        """
    )

    parser.add_argument(
        "audio_file",
        help="Path to the audio/video file (mp3, wav, mp4, m4a, etc.)"
    )

    parser.add_argument(
        "-m", "--model",
        choices=["tiny", "base", "small", "medium", "large"],
        default="base",
        help="Whisper model size (default: base). Larger models are more accurate but slower."
    )

    parser.add_argument(
        "-f", "--format",
        choices=["srt", "txt", "both"],
        default="both",
        help="Output format (default: both)"
    )

    parser.add_argument(
        "--style",
        choices=list(SUBTITLE_STYLES.keys()),
        default="karaoke",
        help="Subtitle style: karaoke=1-2 words, short=2-3, standard=3-5, reading=5-8 (default: karaoke)"
    )

    parser.add_argument(
        "-l", "--language",
        choices=list(LANGUAGE_OPTIONS.keys()),
        default="auto",
        help="Spoken language code, or auto for detection (default: auto)"
    )

    parser.add_argument(
        "-o", "--output",
        help="Output file path (without extension). Default: same as input file"
    )

    args = parser.parse_args()

    # Check if audio file exists
    if not os.path.exists(args.audio_file):
        print(f"Error: Audio file not found: {args.audio_file}")
        sys.exit(1)

    # Determine output file path
    if args.output:
        output_base = args.output
    else:
        output_base = generate_output_filename(args.audio_file)

    temp_audio_file = None
    try:
        # Transcribe audio (or extract from video if MP4)
        result, temp_audio_file = transcribe_audio(args.audio_file, args.model, args.language)

        # Save subtitles (use original input path for filename, not temp audio)
        save_subtitles(result, output_base, args.format, args.style)

        print("\nSUCCESS: Subtitle generation completed successfully!")

    except Exception as e:
        print(f"\nERROR: Error during transcription: {e}")
        sys.exit(1)

    finally:
        # Clean up temporary audio file if it was created
        if temp_audio_file and os.path.exists(temp_audio_file):
            try:
                os.remove(temp_audio_file)
                print(f"Cleaned up temporary audio file: {temp_audio_file}")
            except Exception as e:
                print(f"Warning: Could not delete temporary file: {e}")


if __name__ == "__main__":
    main()
