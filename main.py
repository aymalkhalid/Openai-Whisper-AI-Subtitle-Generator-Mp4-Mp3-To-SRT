"""
AI Subtitle Generator
Converts English audio/video files (MP3, WAV, MP4, etc.) to subtitle text files using OpenAI's Whisper model.
Supports MP4 video files by extracting audio automatically.
"""

import os
import sys
import argparse
from datetime import timedelta
import whisper
import subprocess
import tempfile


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


def create_word_segments(segments, max_words_per_segment=5, min_words_per_segment=3):
    """
    Create subtitle segments with 3-5 words per segment using word-level timestamps.
    Each segment gets its own timestamp based on first and last word.
    
    Args:
        segments: Whisper segments with word_timestamps
        max_words_per_segment: Maximum words per segment (default: 5)
        min_words_per_segment: Minimum words per segment (default: 3)
        
    Returns:
        List of new segments, each with 3-5 words and appropriate timestamps
    """
    new_segments = []
    
    for segment in segments:
        # Get words from segment
        words = segment.get('words', [])
        if not words:
            # Fallback: if no word timestamps, use segment as-is
            new_segments.append(segment)
            continue
        
        # Group words into 3-5 word segments
        current_segment_words = []
        
        for word_info in words:
            word_text = word_info.get('word', '').strip()
            if not word_text:
                continue
            
            # Add word to current segment
            current_segment_words.append(word_info)
            
            # Check if we should create a new segment
            if len(current_segment_words) >= max_words_per_segment:
                # Create segment from current words
                segment_text = ' '.join([w.get('word', '').strip() for w in current_segment_words])
                segment_start = current_segment_words[0].get('start', segment['start'])
                segment_end = current_segment_words[-1].get('end', segment['end'])
                
                new_segments.append({
                    'start': segment_start,
                    'end': segment_end,
                    'text': segment_text
                })
                
                # Start new segment
                current_segment_words = []
        
        # Handle remaining words (if any)
        if current_segment_words:
            # If too few words, try to merge with previous segment
            if len(current_segment_words) < min_words_per_segment and new_segments:
                # Merge with previous segment
                prev_seg = new_segments[-1]
                prev_words_count = len(prev_seg['text'].split())
                
                if prev_words_count + len(current_segment_words) <= max_words_per_segment + 1:
                    # Merge
                    segment_text = ' '.join([w.get('word', '').strip() for w in current_segment_words])
                    prev_seg['text'] += ' ' + segment_text
                    prev_seg['end'] = current_segment_words[-1].get('end', prev_seg['end'])
                else:
                    # Create new segment anyway
                    segment_text = ' '.join([w.get('word', '').strip() for w in current_segment_words])
                    segment_start = current_segment_words[0].get('start', segment['start'])
                    segment_end = current_segment_words[-1].get('end', segment['end'])
                    
                    new_segments.append({
                        'start': segment_start,
                        'end': segment_end,
                        'text': segment_text
                    })
            else:
                # Create segment from remaining words
                segment_text = ' '.join([w.get('word', '').strip() for w in current_segment_words])
                segment_start = current_segment_words[0].get('start', segment['start'])
                segment_end = current_segment_words[-1].get('end', segment['end'])
                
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


def generate_srt_subtitles(segments):
    """Generate SRT format subtitles with 3-5 words per segment"""
    # Create word-based segments (3-5 words each)
    word_segments = create_word_segments(segments)
    
    srt_content = []
    for i, segment in enumerate(word_segments, start=1):
        start_time = format_timestamp(segment['start'])
        end_time = format_timestamp(segment['end'])
        text = segment['text'].strip()
        
        srt_content.append(f"{i}")
        srt_content.append(f"{start_time} --> {end_time}")
        srt_content.append(text)
        srt_content.append("")  # Empty line between subtitles
    
    return "\n".join(srt_content)


def generate_plain_text_subtitles(segments):
    """Generate plain text format with timestamps and 3-5 words per segment"""
    # Create word-based segments (3-5 words each)
    word_segments = create_word_segments(segments)
    
    text_content = []
    for segment in word_segments:
        start_time = format_timestamp(segment['start'])
        end_time = format_timestamp(segment['end'])
        text = segment['text'].strip()
        
        text_content.append(f"[{start_time} --> {end_time}]")
        text_content.append(text)
        text_content.append("")
    
    return "\n".join(text_content)


def transcribe_audio(audio_file, model_size="base", output_format="both"):
    """
    Transcribe audio file to subtitles using Whisper.
    If input is MP4 video, extracts audio first.
    
    Args:
        audio_file: Path to the audio/video file (mp3, wav, mp4, etc.)
        model_size: Whisper model size (tiny, base, small, medium, large)
        output_format: Output format (srt, txt, or both)
    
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
    result = model.transcribe(actual_audio_file, language="en", verbose=True, fp16=False, word_timestamps=True)
    
    return result, temp_audio_file


def save_subtitles(result, output_base_path, output_format="both"):
    """Save subtitles in the specified format(s)"""
    segments = result['segments']
    
    if output_format in ["srt", "both"]:
        srt_content = generate_srt_subtitles(segments)
        srt_file = f"{output_base_path}.srt"
        with open(srt_file, 'w', encoding='utf-8') as f:
            f.write(srt_content)
        print(f"SUCCESS: SRT subtitles saved to: {srt_file}")
    
    if output_format in ["txt", "both"]:
        txt_content = generate_plain_text_subtitles(segments)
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
        result, temp_audio_file = transcribe_audio(args.audio_file, args.model, args.format)
        
        # Save subtitles (use original input path for filename, not temp audio)
        save_subtitles(result, output_base, args.format)
        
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
