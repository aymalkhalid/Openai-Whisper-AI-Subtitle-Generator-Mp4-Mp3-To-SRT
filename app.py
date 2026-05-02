"""
AI Subtitle Generator - Desktop Application
Drag-and-drop or browse audio/video files to generate subtitles.
Supports MP4 video files by extracting audio automatically.
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter import font as tkfont
import threading
from pathlib import Path
import whisper
from datetime import timedelta
import subprocess
import tempfile


LANGUAGE_OPTIONS = {
    "Auto Detect": None,
    "English": "en",
    "Urdu": "ur",
    "Hindi": "hi",
    "Arabic": "ar",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Italian": "it",
    "Portuguese": "pt",
    "Chinese": "zh",
    "Japanese": "ja",
    "Korean": "ko",
}


SUBTITLE_STYLES = {
    "Karaoke (1-2 words)": {"min": 1, "max": 2},
    "Short (2-3 words)": {"min": 2, "max": 3},
    "Standard (3-5 words)": {"min": 3, "max": 5},
    "Reading (5-8 words)": {"min": 5, "max": 8},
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


class SubtitleGeneratorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Subtitle Generator")
        self.root.geometry("700x780")
        self.root.resizable(False, False)

        # Variables
        self.audio_file_path = tk.StringVar()
        self.model_size = tk.StringVar(value="base")
        self.language = tk.StringVar(value="Auto Detect")
        self.subtitle_style = tk.StringVar(value="Karaoke (1-2 words)")
        self.output_srt = tk.BooleanVar(value=True)
        self.output_txt = tk.BooleanVar(value=True)
        self.is_processing = False
        self.whisper_model = None
        self.loaded_model_name = None

        # Setup UI
        self.setup_ui()

        # Enable drag and drop
        self.setup_drag_drop()

    def setup_ui(self):
        """Create the user interface"""
        # Title
        title_font = tkfont.Font(family="Segoe UI", size=18, weight="bold")
        title_label = tk.Label(
            self.root,
            text="🎙️ AI Subtitle Generator",
            font=title_font,
            fg="#2c3e50"
        )
        title_label.pack(pady=20)

        # Drag and Drop Area
        self.drop_frame = tk.Frame(
            self.root,
            bg="#ecf0f1",
            relief=tk.RIDGE,
            borderwidth=2,
            height=200
        )
        self.drop_frame.pack(padx=30, pady=10, fill=tk.X)
        self.drop_frame.pack_propagate(False)  # Maintain fixed height

        drop_label = tk.Label(
            self.drop_frame,
            text="📁 Drag & Drop Audio/Video File Here\n\n(MP3, WAV, MP4, M4A, FLAC, etc.)\n\nor",
            font=("Segoe UI", 11),
            bg="#ecf0f1",
            fg="#7f8c8d",
            justify=tk.CENTER
        )
        drop_label.pack(expand=True, pady=(20, 5))

        # Browse Button
        browse_btn = tk.Button(
            self.drop_frame,
            text="📂 Browse Files",
            command=self.browse_file,
            font=("Segoe UI", 10, "bold"),
            bg="#3498db",
            fg="white",
            activebackground="#2980b9",
            activeforeground="white",
            cursor="hand2",
            padx=20,
            pady=8,
            relief=tk.FLAT
        )
        browse_btn.pack(pady=(0, 20))

        # Selected File Display
        file_frame = tk.Frame(self.root)
        file_frame.pack(padx=30, pady=10, fill=tk.X)

        tk.Label(
            file_frame,
            text="Selected File:",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor=tk.W)

        self.file_label = tk.Label(
            file_frame,
            textvariable=self.audio_file_path,
            font=("Segoe UI", 9),
            fg="#27ae60",
            anchor=tk.W,
            wraplength=640
        )
        self.file_label.pack(anchor=tk.W, pady=5)

        # Settings Frame
        settings_frame = tk.LabelFrame(
            self.root,
            text="Settings",
            font=("Segoe UI", 10, "bold"),
            padx=15,
            pady=15
        )
        settings_frame.pack(padx=30, pady=10, fill=tk.X)

        # Model Selection
        model_frame = tk.Frame(settings_frame)
        model_frame.pack(fill=tk.X, pady=5)

        tk.Label(
            model_frame,
            text="AI Model:",
            font=("Segoe UI", 9)
        ).pack(side=tk.LEFT)

        model_combo = ttk.Combobox(
            model_frame,
            textvariable=self.model_size,
            values=["tiny", "base", "small", "medium", "large"],
            state="readonly",
            width=15,
            font=("Segoe UI", 9)
        )
        model_combo.pack(side=tk.LEFT, padx=10)

        tk.Label(
            model_frame,
            text="(tiny=fastest, large=most accurate)",
            font=("Segoe UI", 8),
            fg="#7f8c8d"
        ).pack(side=tk.LEFT)

        # Language Selection
        language_frame = tk.Frame(settings_frame)
        language_frame.pack(fill=tk.X, pady=5)

        tk.Label(
            language_frame,
            text="Language:",
            font=("Segoe UI", 9)
        ).pack(side=tk.LEFT)

        language_combo = ttk.Combobox(
            language_frame,
            textvariable=self.language,
            values=list(LANGUAGE_OPTIONS.keys()),
            state="readonly",
            width=18,
            font=("Segoe UI", 9)
        )
        language_combo.pack(side=tk.LEFT, padx=10)

        tk.Label(
            language_frame,
            text="(Auto Detect lets Whisper choose)",
            font=("Segoe UI", 8),
            fg="#7f8c8d"
        ).pack(side=tk.LEFT)

        # Subtitle Style Selection
        style_frame = tk.Frame(settings_frame)
        style_frame.pack(fill=tk.X, pady=5)

        tk.Label(
            style_frame,
            text="Subtitle Style:",
            font=("Segoe UI", 9)
        ).pack(side=tk.LEFT)

        style_combo = ttk.Combobox(
            style_frame,
            textvariable=self.subtitle_style,
            values=list(SUBTITLE_STYLES.keys()),
            state="readonly",
            width=22,
            font=("Segoe UI", 9)
        )
        style_combo.pack(side=tk.LEFT, padx=10)

        tk.Label(
            style_frame,
            text="(Karaoke is best for short-form video)",
            font=("Segoe UI", 8),
            fg="#7f8c8d"
        ).pack(side=tk.LEFT)

        # Output Format
        output_frame = tk.Frame(settings_frame)
        output_frame.pack(fill=tk.X, pady=10)

        tk.Label(
            output_frame,
            text="Output Formats:",
            font=("Segoe UI", 9)
        ).pack(side=tk.LEFT)

        tk.Checkbutton(
            output_frame,
            text="SRT (Subtitle)",
            variable=self.output_srt,
            font=("Segoe UI", 9)
        ).pack(side=tk.LEFT, padx=10)

        tk.Checkbutton(
            output_frame,
            text="TXT (Plain Text)",
            variable=self.output_txt,
            font=("Segoe UI", 9)
        ).pack(side=tk.LEFT)

        # Progress Bar
        self.progress_frame = tk.Frame(self.root)
        self.progress_frame.pack(padx=30, pady=10, fill=tk.X)

        self.progress_label = tk.Label(
            self.progress_frame,
            text="Ready to process audio",
            font=("Segoe UI", 9),
            fg="#7f8c8d"
        )
        self.progress_label.pack(anchor=tk.W)

        self.progress_bar = ttk.Progressbar(
            self.progress_frame,
            mode='indeterminate',
            length=640
        )
        self.progress_bar.pack(pady=5, fill=tk.X)

        # Generate Button
        self.generate_btn = tk.Button(
            self.root,
            text="🚀 Generate Subtitles",
            command=self.generate_subtitles,
            font=("Segoe UI", 12, "bold"),
            bg="#27ae60",
            fg="white",
            activebackground="#229954",
            activeforeground="white",
            cursor="hand2",
            padx=30,
            pady=15,
            relief=tk.FLAT,
            state=tk.DISABLED
        )
        self.generate_btn.pack(pady=20)

    def setup_drag_drop(self):
        """Setup drag and drop functionality"""
        # Check if TkinterDnD is available
        if hasattr(self.root, 'drop_target_register'):
            # TkinterDnD is available
            try:
                self.drop_frame.drop_target_register('DND_Files')
                self.drop_frame.dnd_bind('<<Drop>>', self.on_drop)
            except:
                pass

        # Fallback: Make drop frame clickable to browse
        self.drop_frame.bind("<Button-1>", lambda e: self.browse_file())

    def on_drop(self, event):
        """Handle file drop event"""
        try:
            files = self.root.tk.splitlist(event.data)
            if files:
                file_path = files[0].strip('{}').strip('"')
                self.set_audio_file(file_path)
        except:
            pass

    def browse_file(self):
        """Open file browser dialog"""
        file_path = filedialog.askopenfilename(
            title="Select Audio or Video File",
            filetypes=[
                ("Audio/Video Files", "*.mp3 *.wav *.m4a *.flac *.ogg *.wma *.aac *.mp4"),
                ("Video Files", "*.mp4"),
                ("Audio Files", "*.mp3 *.wav *.m4a *.flac *.ogg *.wma *.aac"),
                ("MP3 Files", "*.mp3"),
                ("WAV Files", "*.wav"),
                ("All Files", "*.*")
            ]
        )
        if file_path:
            self.set_audio_file(file_path)

    def set_audio_file(self, file_path):
        """Set the selected audio file"""
        if not os.path.exists(file_path):
            messagebox.showerror("Error", "File not found!")
            return

        # Validate file extension
        valid_extensions = ['.mp3', '.wav', '.m4a', '.flac', '.ogg', '.wma', '.aac', '.mp4']
        file_ext = os.path.splitext(file_path)[1].lower()

        if file_ext not in valid_extensions:
            messagebox.showwarning(
                "Invalid File",
                f"Please select a valid audio or video file.\nSupported formats: MP3, WAV, M4A, FLAC, OGG, WMA, AAC, MP4"
            )
            return

        self.audio_file_path.set(file_path)
        self.generate_btn.config(state=tk.NORMAL)
        self.progress_label.config(text=f"Ready to process: {os.path.basename(file_path)}")

    def format_timestamp(self, seconds):
        """Convert seconds to SRT timestamp format"""
        td = timedelta(seconds=seconds)
        hours = td.seconds // 3600
        minutes = (td.seconds % 3600) // 60
        secs = td.seconds % 60
        millis = td.microseconds // 1000
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def get_subtitle_style_limits(self):
        """Return min/max word settings for the selected subtitle style"""
        return SUBTITLE_STYLES.get(self.subtitle_style.get(), SUBTITLE_STYLES["Karaoke (1-2 words)"])

    def get_language_code(self):
        """Return Whisper language code for the selected language, or None for auto detect"""
        return LANGUAGE_OPTIONS.get(self.language.get())

    def generate_srt_content(self, segments, max_words_per_segment=2, min_words_per_segment=1):
        """Generate SRT format content with the selected subtitle style"""
        word_segments = create_word_segments(
            segments,
            max_words_per_segment=max_words_per_segment,
            min_words_per_segment=min_words_per_segment
        )

        srt_content = []
        for i, segment in enumerate(word_segments, start=1):
            start_time = self.format_timestamp(segment['start'])
            end_time = self.format_timestamp(segment['end'])
            text = clean_srt_subtitle_text(segment['text'])

            srt_content.append(f"{i}")
            srt_content.append(f"{start_time} --> {end_time}")
            srt_content.append(text)
            srt_content.append("")

        return "\n".join(srt_content)

    def generate_txt_content(self, segments, max_words_per_segment=2, min_words_per_segment=1):
        """Generate plain text format content with the selected subtitle style"""
        word_segments = create_word_segments(
            segments,
            max_words_per_segment=max_words_per_segment,
            min_words_per_segment=min_words_per_segment
        )

        txt_content = []
        for segment in word_segments:
            start_time = self.format_timestamp(segment['start'])
            end_time = self.format_timestamp(segment['end'])
            text = segment['text'].strip()

            txt_content.append(f"[{start_time} --> {end_time}]")
            txt_content.append(text)
            txt_content.append("")

        return "\n".join(txt_content)

    def generate_subtitles(self):
        """Start subtitle generation in a separate thread"""
        if not self.audio_file_path.get():
            messagebox.showwarning("No File", "Please select an audio file first!")
            return

        if not self.output_srt.get() and not self.output_txt.get():
            messagebox.showwarning("No Output", "Please select at least one output format!")
            return

        # Start processing in background thread
        self.is_processing = True
        self.generate_btn.config(state=tk.DISABLED)
        self.progress_bar.start(10)

        thread = threading.Thread(target=self.process_audio, daemon=True)
        thread.start()

    def process_audio(self):
        """Process audio file (runs in background thread)"""
        temp_audio_file = None
        try:
            input_path = self.audio_file_path.get()
            model_name = self.model_size.get()
            language_code = self.get_language_code()
            subtitle_limits = self.get_subtitle_style_limits()

            # Check if input is MP4 video file
            file_ext = os.path.splitext(input_path)[1].lower()
            is_video = file_ext == '.mp4'

            # If MP4, extract audio first
            if is_video:
                self.update_progress("Extracting audio from video file...")
                temp_audio_file = extract_audio_from_video(input_path)
                audio_path = temp_audio_file
                self.update_progress("Audio extraction completed. Loading Whisper model...")
            else:
                audio_path = input_path
                self.update_progress(f"Loading Whisper model: {model_name}...")

            # Load model only when needed
            if self.whisper_model is None or self.loaded_model_name != model_name:
                self.update_progress(f"Loading Whisper model: {model_name}...")
                self.whisper_model = whisper.load_model(model_name)
                self.loaded_model_name = model_name

            # Transcribe with word-level timestamps for better segment control
            self.update_progress(f"Transcribing audio: {os.path.basename(input_path)}...")
            transcribe_options = {
                "fp16": False,
                "word_timestamps": True
            }
            if language_code:
                transcribe_options["language"] = language_code
            result = self.whisper_model.transcribe(audio_path, **transcribe_options)

            # Save outputs (use original input path for filename, not temp audio)
            self.update_progress("Generating subtitle files...")
            output_base = generate_output_filename(input_path)

            saved_files = []

            if self.output_srt.get():
                srt_content = self.generate_srt_content(
                    result['segments'],
                    max_words_per_segment=subtitle_limits["max"],
                    min_words_per_segment=subtitle_limits["min"]
                )
                srt_file = f"{output_base}.srt"
                with open(srt_file, 'w', encoding='utf-8') as f:
                    f.write(srt_content)
                saved_files.append(srt_file)

            if self.output_txt.get():
                txt_content = self.generate_txt_content(
                    result['segments'],
                    max_words_per_segment=subtitle_limits["max"],
                    min_words_per_segment=subtitle_limits["min"]
                )
                txt_file = f"{output_base}.txt"
                with open(txt_file, 'w', encoding='utf-8') as f:
                    f.write(txt_content)
                saved_files.append(txt_file)

            # Also save full transcription
            full_text = result['text'].strip()
            full_text_file = f"{output_base}_full.txt"
            with open(full_text_file, 'w', encoding='utf-8') as f:
                f.write(full_text)
            saved_files.append(full_text_file)

            # Success
            self.update_progress("✓ Subtitle generation completed!")
            self.root.after(100, lambda: self.show_success(saved_files))

        except Exception as e:
            error_msg = f"Error during transcription: {str(e)}"
            self.update_progress(f"✗ {error_msg}")
            self.root.after(100, lambda: messagebox.showerror("Error", error_msg))

        finally:
            # Clean up temporary audio file if it was created
            if temp_audio_file and os.path.exists(temp_audio_file):
                try:
                    os.remove(temp_audio_file)
                except:
                    pass  # Ignore cleanup errors

            self.is_processing = False
            self.root.after(100, self.reset_ui)

    def update_progress(self, message):
        """Update progress label (thread-safe)"""
        self.root.after(0, lambda: self.progress_label.config(text=message))

    def show_success(self, saved_files):
        """Show success message"""
        file_list = "\n".join([f"✓ {os.path.basename(f)}" for f in saved_files])
        messagebox.showinfo(
            "Success!",
            f"Subtitles generated successfully!\n\nSaved files:\n{file_list}"
        )

    def reset_ui(self):
        """Reset UI after processing"""
        self.progress_bar.stop()
        self.generate_btn.config(state=tk.NORMAL)
        self.progress_label.config(text="Ready to process another audio file")


def main():
    """Main function to run the application"""
    # Try to use TkinterDnD for drag-and-drop support
    try:
        from tkinterdnd2 import TkinterDnD
        root = TkinterDnD.Tk()
    except ImportError:
        # Fall back to standard Tkinter
        root = tk.Tk()
        print("Note: Install 'tkinterdnd2' for drag-and-drop support")
        print("Run: pip install tkinterdnd2")

    app = SubtitleGeneratorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
