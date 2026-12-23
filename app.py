"""Tkinter desktop entry point for the AI Subtitle Generator."""

import gc
import os
import queue
import sys
import threading
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk

from subtitle_core import (
    LANGUAGE_OPTIONS,
    MAX_HINT_TOKENS,
    MAX_INITIAL_PROMPT_CHARS,
    MODEL_DOWNLOAD_NOTICE,
    MODEL_NAMES,
    STYLE_LABEL_TO_KEY,
    SUBTITLE_STYLES,
    Terminology,
    analyze_caption_quality,
    count_hint_tokens,
    detect_compute_backend,
    ffmpeg_missing_message,
    find_existing_outputs,
    find_ffmpeg_executable,
    generate_output_filename,
    get_model_cache_info,
    get_terminology_path,
    load_terminology,
    load_whisper_model,
    normalize_initial_prompt,
    parse_correction_rules,
    save_subtitles,
    save_terminology,
    transcribe_file,
    validate_input_file,
)


@dataclass(frozen=True)
class GenerationRequest:
    input_path: str
    model_name: str
    language_code: str | None
    subtitle_style: str
    output_format: str
    output_base: str
    overwrite: bool
    ffmpeg_path: str
    initial_prompt: str | None = None
    carry_initial_prompt: bool = False
    corrections: tuple[tuple[str, str], ...] = ()
    strip_srt_punctuation: bool = True


def app_icon_path():
    """Locate the icon in the source tree or the unpacked executable."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "assets" / "app.ico"


def apply_window_icon(root):
    """Use the app icon for every window; the default icon is a safe fallback."""
    try:
        root.iconbitmap(default=str(app_icon_path()))
    except tk.TclError:
        pass


def fit_window(width, height, work_area, frame_size, center=None):
    """Return the client height and outer position that keep a window on screen."""
    left, top, right, bottom = work_area
    frame_width, frame_height = frame_size
    height = max(1, min(height, bottom - top - frame_height))
    outer_width, outer_height = width + frame_width, height + frame_height
    center_x, center_y = center or ((left + right) // 2, (top + bottom) // 2)
    x = max(left, min(center_x - outer_width // 2, right - outer_width))
    y = max(top, min(center_y - outer_height // 2, bottom - outer_height))
    return height, x, y


def get_work_area(window):
    """Return the monitor area without the taskbar, and the window frame size."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.WinDLL("user32")
        user32.MonitorFromWindow.argtypes = (wintypes.HWND, wintypes.DWORD)
        user32.MonitorFromWindow.restype = wintypes.HANDLE
        user32.GetMonitorInfoW.argtypes = (wintypes.HANDLE, ctypes.c_void_p)
        # MONITORINFO: size, monitor rectangle, work rectangle, flags.
        info = (wintypes.LONG * 10)(40)
        monitor = user32.MonitorFromWindow(window.winfo_id(), 2)  # nearest monitor
        if user32.GetMonitorInfoW(monitor, info):
            metric = user32.GetSystemMetrics
            border = metric(92) + metric(33)  # padded border and sizing frame
            return tuple(info[5:9]), (2 * border, 2 * border + metric(4))  # caption
    # Without system details, leave room for a typical title bar and taskbar.
    return (0, 0, window.winfo_screenwidth(), window.winfo_screenheight() - 48), (16, 40)


class SubtitleGeneratorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Subtitle Generator")
        apply_window_icon(self.root)
        height, x, y = fit_window(700, 808, *get_work_area(self.root))
        self.root.geometry(f"700x{height}+{x}+{y}")
        self.root.minsize(700, min(400, height))
        self.root.resizable(False, True)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.audio_file_path = tk.StringVar()
        self.model_size = tk.StringVar(value="base")
        self.language = tk.StringVar(value="Auto Detect")
        self.subtitle_style = tk.StringVar(value=SUBTITLE_STYLES["karaoke"]["label"])
        self.output_srt = tk.BooleanVar(value=True)
        self.output_txt = tk.BooleanVar(value=True)
        self.strip_srt_punctuation = tk.BooleanVar(value=True)
        self.terminology_summary = tk.StringVar(value="No hints or corrections")
        self.model_status = tk.StringVar(value="Checking model cache and compute device…")
        self.initial_prompt = None
        self.carry_initial_prompt = False
        self.correction_rules = ()
        self.correction_rules_text = ""

        self.is_processing = False
        self.worker_thread = None
        self.ui_events = queue.Queue()
        self.whisper_model = None
        self.loaded_model_name = None
        self.compute_backend = None
        self.ffmpeg_path = find_ffmpeg_executable()

        self.setup_ui()
        self.setup_drag_drop()
        self._refresh_model_status()
        self._restore_terminology()
        self.root.after(50, self._drain_ui_events)
        threading.Thread(target=self._detect_compute_backend, daemon=True).start()

    def setup_ui(self):
        # Everything above the progress area scrolls when the window is short.
        self.canvas = tk.Canvas(self.root, highlightthickness=0)
        self.content = tk.Frame(self.canvas)
        self.content_item = self.canvas.create_window(0, 0, window=self.content, anchor=tk.NW)
        self.scrollbar = ttk.Scrollbar(
            self.root, command=self.canvas.yview, takefocus=False
        )
        self.canvas.config(yscrollcommand=self.scrollbar.set)
        self.canvas.bind("<Configure>", self._update_scrolling)
        self.content.bind("<Configure>", self._update_scrolling)
        self.root.bind("<MouseWheel>", self._on_mouse_wheel)
        self.root.bind("<<TraverseIn>>", self._scroll_to_focus)

        title_font = tkfont.Font(family="Segoe UI", size=18, weight="bold")
        tk.Label(
            self.content,
            text="🎙️ AI Subtitle Generator",
            font=title_font,
            fg="#2c3e50",
        ).pack(pady=20)

        self.drop_frame = tk.Frame(
            self.content,
            bg="#ecf0f1",
            relief=tk.RIDGE,
            borderwidth=2,
        )
        self.drop_frame.pack(padx=30, pady=10, fill=tk.X)

        ffmpeg_status = "FFmpeg ready" if self.ffmpeg_path else "FFmpeg is required"
        supported_formats = "MP3, WAV, M4A, FLAC, OGG, WMA, AAC, MP4"
        tk.Label(
            self.drop_frame,
            text=(
                "📁 Drag & Drop Audio/Video File Here\n\n"
                f"({supported_formats})\n{ffmpeg_status}\n\nor"
            ),
            font=("Segoe UI", 11),
            bg="#ecf0f1",
            fg="#7f8c8d",
            justify=tk.CENTER,
        ).pack(expand=True, pady=(10, 5))

        self.browse_btn = tk.Button(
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
            relief=tk.FLAT,
        )
        self.browse_btn.pack(pady=(0, 10))

        file_frame = tk.Frame(self.content)
        file_frame.pack(padx=30, pady=10, fill=tk.X)
        tk.Label(file_frame, text="Selected File:", font=("Segoe UI", 10, "bold")).pack(
            anchor=tk.W
        )
        self.file_label = tk.Label(
            file_frame,
            textvariable=self.audio_file_path,
            font=("Segoe UI", 9),
            fg="#27ae60",
            anchor=tk.W,
            wraplength=640,
        )
        self.file_label.pack(anchor=tk.W, pady=5)

        settings_frame = tk.LabelFrame(
            self.content,
            text="Settings",
            font=("Segoe UI", 10, "bold"),
            padx=15,
            pady=15,
        )
        settings_frame.pack(padx=30, pady=10, fill=tk.X)

        model_frame = tk.Frame(settings_frame)
        model_frame.pack(fill=tk.X, pady=5)
        tk.Label(model_frame, text="AI Model:", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.model_combo = ttk.Combobox(
            model_frame,
            textvariable=self.model_size,
            values=MODEL_NAMES,
            state="readonly",
            width=15,
            font=("Segoe UI", 9),
        )
        self.model_combo.pack(side=tk.LEFT, padx=10)
        self.model_combo.bind("<<ComboboxSelected>>", self._refresh_model_status)
        tk.Label(
            model_frame,
            textvariable=self.model_status,
            font=("Segoe UI", 8),
            fg="#7f8c8d",
            justify=tk.LEFT,
            wraplength=390,
        ).pack(side=tk.LEFT)

        language_frame = tk.Frame(settings_frame)
        language_frame.pack(fill=tk.X, pady=5)
        tk.Label(language_frame, text="Language:", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.language_combo = ttk.Combobox(
            language_frame,
            textvariable=self.language,
            values=tuple(LANGUAGE_OPTIONS),
            state="readonly",
            width=18,
            font=("Segoe UI", 9),
        )
        self.language_combo.pack(side=tk.LEFT, padx=10)
        tk.Label(
            language_frame,
            text="(Auto Detect lets Whisper choose)",
            font=("Segoe UI", 8),
            fg="#7f8c8d",
        ).pack(side=tk.LEFT)

        style_frame = tk.Frame(settings_frame)
        style_frame.pack(fill=tk.X, pady=5)
        tk.Label(style_frame, text="Subtitle Style:", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.style_combo = ttk.Combobox(
            style_frame,
            textvariable=self.subtitle_style,
            values=tuple(STYLE_LABEL_TO_KEY),
            state="readonly",
            width=22,
            font=("Segoe UI", 9),
        )
        self.style_combo.pack(side=tk.LEFT, padx=10)
        tk.Label(
            style_frame,
            text="(Karaoke is best for short-form video)",
            font=("Segoe UI", 8),
            fg="#7f8c8d",
        ).pack(side=tk.LEFT)

        output_frame = tk.Frame(settings_frame)
        output_frame.pack(fill=tk.X, pady=10)
        tk.Label(output_frame, text="Output Formats:", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.srt_checkbutton = tk.Checkbutton(
            output_frame,
            text="SRT (Subtitle)",
            variable=self.output_srt,
            font=("Segoe UI", 9),
        )
        self.srt_checkbutton.pack(side=tk.LEFT, padx=10)
        self.txt_checkbutton = tk.Checkbutton(
            output_frame,
            text="TXT (Plain Text)",
            variable=self.output_txt,
            font=("Segoe UI", 9),
        )
        self.txt_checkbutton.pack(side=tk.LEFT)

        quality_frame = tk.Frame(settings_frame)
        quality_frame.pack(fill=tk.X, pady=(0, 4))
        tk.Label(quality_frame, text="Caption Quality:", font=("Segoe UI", 9)).pack(
            side=tk.LEFT
        )
        self.punctuation_checkbutton = tk.Checkbutton(
            quality_frame,
            text="Clean punctuation from SRT text",
            variable=self.strip_srt_punctuation,
            font=("Segoe UI", 9),
        )
        self.punctuation_checkbutton.pack(side=tk.LEFT, padx=10)
        tk.Label(
            quality_frame,
            text="(styles also control line length)",
            font=("Segoe UI", 8),
            fg="#7f8c8d",
        ).pack(side=tk.LEFT)

        terminology_frame = tk.Frame(settings_frame)
        terminology_frame.pack(fill=tk.X, pady=(4, 0))
        tk.Label(
            terminology_frame,
            text="Terminology:",
            font=("Segoe UI", 9),
        ).pack(side=tk.LEFT)
        self.terminology_button = tk.Button(
            terminology_frame,
            text="Configure…",
            command=self.open_terminology_dialog,
            font=("Segoe UI", 9),
            padx=10,
            relief=tk.GROOVE,
        )
        self.terminology_button.pack(side=tk.LEFT, padx=10)
        tk.Label(
            terminology_frame,
            textvariable=self.terminology_summary,
            font=("Segoe UI", 8),
            fg="#7f8c8d",
        ).pack(side=tk.LEFT)

        self.progress_frame = tk.Frame(self.root)
        self.progress_label = tk.Label(
            self.progress_frame,
            text="Ready to process audio",
            font=("Segoe UI", 9),
            fg="#7f8c8d",
        )
        self.progress_label.pack(anchor=tk.W)
        self.progress_bar = ttk.Progressbar(
            self.progress_frame,
            mode="indeterminate",
            length=640,
        )
        self.progress_bar.pack(pady=5, fill=tk.X)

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
            pady=5,
            relief=tk.FLAT,
            state=tk.DISABLED,
        )
        # Pack from the bottom so a short window shrinks only the scrolling part.
        self.generate_btn.pack(side=tk.BOTTOM, pady=20)
        self.progress_frame.pack(side=tk.BOTTOM, padx=30, pady=10, fill=tk.X)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        for combo in (self.model_combo, self.language_combo, self.style_combo):
            combo.bind("<MouseWheel>", self._on_mouse_wheel)

    def _update_scrolling(self, _event=None):
        """Match the scroll area to the content and show the scrollbar if needed."""
        width, height = self.canvas.winfo_width(), self.content.winfo_reqheight()
        self.canvas.itemconfigure(self.content_item, width=width)
        self.canvas.config(scrollregion=(0, 0, width, height))
        if height > self.canvas.winfo_height():
            # The scrollbar sits in the side margin, so the content keeps its width.
            self.scrollbar.place(in_=self.canvas, relx=1, anchor=tk.NE, relheight=1)
        else:
            self.scrollbar.place_forget()

    def _scroll_to(self, top):
        height = self.content.winfo_reqheight()
        if height > self.canvas.winfo_height():
            self.canvas.yview_moveto(max(0, top) / height)

    def _on_mouse_wheel(self, event):
        self._scroll_to(self.canvas.canvasy(0) - event.delta / 2)
        return "break"  # keeps the wheel from changing a dropdown's value

    def _scroll_to_focus(self, event):
        """Show a control that was reached with the Tab key."""
        if not str(event.widget).startswith(f"{self.content}."):
            return
        top = event.widget.winfo_rooty() - self.content.winfo_rooty() - 10
        bottom = top + event.widget.winfo_height() + 20
        view_top, view_height = self.canvas.canvasy(0), self.canvas.winfo_height()
        if top < view_top:
            self._scroll_to(top)
        elif bottom > view_top + view_height:
            self._scroll_to(bottom - view_height)

    def setup_drag_drop(self):
        if hasattr(self.root, "drop_target_register"):
            try:
                self.drop_frame.drop_target_register("DND_Files")
                self.drop_frame.dnd_bind("<<Drop>>", self.on_drop)
            except (AttributeError, tk.TclError):
                pass
        self.drop_frame.bind("<Button-1>", lambda _event: self.browse_file())

    def on_drop(self, event):
        if self.is_processing:
            return
        try:
            files = self.root.tk.splitlist(event.data)
            if files:
                self.set_audio_file(files[0].strip("{}").strip('"'))
        except (AttributeError, tk.TclError):
            pass

    def browse_file(self):
        if self.is_processing:
            return
        file_path = filedialog.askopenfilename(
            title="Select Audio or Video File",
            filetypes=[
                ("Audio/Video Files", "*.mp3 *.wav *.m4a *.flac *.ogg *.wma *.aac *.mp4"),
                ("Audio Files", "*.mp3 *.wav *.m4a *.flac *.ogg *.wma *.aac"),
                ("MP4 Video Files", "*.mp4"),
                ("All Files", "*.*"),
            ],
        )
        if file_path:
            self.set_audio_file(file_path)

    def set_audio_file(self, file_path):
        if self.is_processing:
            return
        try:
            validate_input_file(file_path)
        except (FileNotFoundError, ValueError) as error:
            messagebox.showwarning("Invalid File", str(error))
            return

        self.ffmpeg_path = find_ffmpeg_executable()
        if not self.ffmpeg_path:
            messagebox.showwarning("FFmpeg Required", ffmpeg_missing_message())
            return

        self.audio_file_path.set(file_path)
        self.generate_btn.config(state=tk.NORMAL)
        self.progress_label.config(text=f"Ready to process: {os.path.basename(file_path)}")

    def _selected_output_format(self):
        if self.output_srt.get() and self.output_txt.get():
            return "both"
        if self.output_srt.get():
            return "srt"
        if self.output_txt.get():
            return "txt"
        return None

    def _detect_compute_backend(self):
        """Detect Torch acceleration away from Tk's main thread."""
        try:
            backend = detect_compute_backend()
        except Exception as error:
            self.ui_events.put(("device_error", str(error)))
            return
        self.ui_events.put(("device", backend))

    def _refresh_model_status(self, _event=None):
        """Show whether the selected model is in memory, cached, or missing."""
        model_name = self.model_size.get()
        if self.whisper_model is not None and self.loaded_model_name == model_name:
            model_description = "loaded in memory"
        else:
            try:
                cache_info = get_model_cache_info(model_name)
            except (OSError, ValueError):
                model_description = "cache status unavailable"
            else:
                cache_descriptions = {
                    "present": "cached on disk",
                    "missing": "not downloaded",
                    "incomplete": "incomplete cache; download required",
                    "invalid": "invalid cache path",
                }
                model_description = cache_descriptions[cache_info.state]

        details = [f"{model_name}: {model_description}"]
        if model_name == "turbo":
            details.append("recommended fast, high-quality option")
        if self.compute_backend is not None:
            details.append(self.compute_backend.label)
            if model_name == "large" and not self.compute_backend.accelerated:
                details.append("very slow on CPU; use turbo")
        self.model_status.set(" • ".join(details))

    def _set_terminology(self, terminology: Terminology):
        """Make terminology active for later jobs and update the main screen."""
        self.initial_prompt = terminology.initial_prompt
        self.carry_initial_prompt = terminology.carry_initial_prompt
        self.correction_rules = parse_correction_rules(terminology.rules_text)
        self.correction_rules_text = terminology.rules_text

        summary_parts = []
        if self.initial_prompt:
            summary_parts.append(f"{len(self.initial_prompt)}-character hint")
        if self.correction_rules:
            summary_parts.append(f"{len(self.correction_rules)} correction(s)")
        self.terminology_summary.set(
            ", ".join(summary_parts) if summary_parts else "No hints or corrections"
        )

    def _restore_terminology(self):
        """Load terminology saved by an earlier run without blocking startup."""
        try:
            self._set_terminology(load_terminology())
        except (OSError, ValueError) as error:
            self.terminology_summary.set("Saved terminology could not be loaded")
            message = (
                f"{get_terminology_path()}\n\n{error}\n\n"
                "The file has not been changed. Saving new terminology will replace it."
            )
            self.root.after(
                100,
                lambda: messagebox.showwarning("Saved Terminology Not Loaded", message),
            )

    def open_terminology_dialog(self):
        """Edit saved Whisper hints and deterministic correction rules."""
        if self.is_processing:
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Terminology and Vocabulary")
        center = (
            self.root.winfo_rootx() + self.root.winfo_width() // 2,
            self.root.winfo_rooty() + self.root.winfo_height() // 2,
        )
        height, x, y = fit_window(620, 560, *get_work_area(self.root), center)
        dialog.geometry(f"620x{height}+{x}+{y}")
        dialog.minsize(560, min(500, height))
        dialog.transient(self.root)
        dialog.grab_set()

        content = tk.Frame(dialog, padx=18, pady=16)
        content.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            content,
            text="Vocabulary hints",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor=tk.W)
        tk.Label(
            content,
            text=(
                "Names, brands, and technical terms that Whisper should expect. "
                "Hints improve probability but do not guarantee spelling."
            ),
            font=("Segoe UI", 9),
            fg="#555555",
            justify=tk.LEFT,
            wraplength=570,
        ).pack(anchor=tk.W, pady=(2, 6))

        prompt_text = tk.Text(content, height=5, wrap=tk.WORD, font=("Segoe UI", 9))
        prompt_text.pack(fill=tk.X)
        if self.initial_prompt:
            prompt_text.insert("1.0", self.initial_prompt)

        prompt_count = tk.StringVar()

        def update_prompt_count(_event=None):
            prompt = prompt_text.get("1.0", "end-1c")
            token_count = count_hint_tokens(prompt)
            count_text = f"{len(prompt)}/{MAX_INITIAL_PROMPT_CHARS} characters"
            if token_count is not None:
                count_text += f" • {token_count}/{MAX_HINT_TOKENS} tokens"
            too_long = len(prompt) > MAX_INITIAL_PROMPT_CHARS or (
                token_count is not None and token_count > MAX_HINT_TOKENS
            )
            if too_long:
                count_text = f"Too long for Whisper: {count_text}"
            prompt_count.set(count_text)
            prompt_count_label.config(fg="#c0392b" if too_long else "#7f8c8d")
            prompt_text.edit_modified(False)

        prompt_count_label = tk.Label(
            content,
            textvariable=prompt_count,
            font=("Segoe UI", 8),
            fg="#7f8c8d",
        )
        prompt_count_label.pack(anchor=tk.E)
        update_prompt_count()
        # <<Modified>> also reports text pasted or cut with the mouse.
        prompt_text.bind("<<Modified>>", update_prompt_count)

        carry_prompt = tk.BooleanVar(value=self.carry_initial_prompt)
        tk.Checkbutton(
            content,
            text="Apply vocabulary hints to every decoding window (advanced; useful for long files)",
            variable=carry_prompt,
            font=("Segoe UI", 9),
        ).pack(anchor=tk.W, pady=(2, 12))

        tk.Label(
            content,
            text="Guaranteed phrase corrections",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor=tk.W)
        tk.Label(
            content,
            text=(
                "One rule per line: heard phrase => preferred phrase. "
                "Matching ignores capitals and allows hyphens between words. "
                "Lines starting with # are comments."
            ),
            font=("Segoe UI", 9),
            fg="#555555",
            justify=tk.LEFT,
            wraplength=570,
        ).pack(anchor=tk.W, pady=(2, 6))

        corrections_text = tk.Text(content, height=10, wrap=tk.WORD, font=("Consolas", 9))
        corrections_text.pack(fill=tk.BOTH, expand=True)
        if self.correction_rules_text:
            corrections_text.insert("1.0", self.correction_rules_text)

        # Packed before the text box so a short dialog shrinks the text box first.
        save_note = tk.Label(
            content,
            text="Save keeps these on this PC for the next time you open the app.",
            font=("Segoe UI", 9),
            fg="#555555",
        )
        save_note.pack(side=tk.BOTTOM, anchor=tk.W, pady=(6, 0), before=corrections_text)

        button_frame = tk.Frame(content)
        button_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(12, 0), before=save_note)

        def load_rules_file():
            rules_path = filedialog.askopenfilename(
                parent=dialog,
                title="Load Correction Rules",
                filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
            )
            if not rules_path:
                return
            try:
                rules_content = Path(rules_path).read_text(encoding="utf-8-sig")
                parse_correction_rules(rules_content)
            except (OSError, UnicodeError, ValueError) as error:
                messagebox.showerror("Invalid Correction File", str(error), parent=dialog)
                return
            corrections_text.delete("1.0", tk.END)
            corrections_text.insert("1.0", rules_content)

        def save_and_close():
            try:
                initial_prompt = normalize_initial_prompt(prompt_text.get("1.0", "end-1c"))
                rules_text = corrections_text.get("1.0", "end-1c").strip()
                parse_correction_rules(rules_text)
                if carry_prompt.get() and not initial_prompt:
                    raise ValueError(
                        "Applying hints to every window requires non-empty vocabulary hints"
                    )
            except ValueError as error:
                messagebox.showerror("Invalid Terminology", str(error), parent=dialog)
                return

            hint_tokens = count_hint_tokens(initial_prompt)
            if hint_tokens is not None and hint_tokens > MAX_HINT_TOKENS:
                keep_hints = messagebox.askyesno(
                    "Vocabulary Hints Too Long",
                    f"These hints use {hint_tokens} tokens, but Whisper can use only "
                    f"{MAX_HINT_TOKENS}. Some or all of them will be ignored.\n\nSave anyway?",
                    default=messagebox.NO,
                    parent=dialog,
                )
                if not keep_hints:
                    return

            terminology = Terminology(initial_prompt, carry_prompt.get(), rules_text)
            self._set_terminology(terminology)
            try:
                save_terminology(terminology)
            except OSError as error:
                messagebox.showwarning(
                    "Terminology Not Saved",
                    "These settings will work until you close the app, but could not be "
                    f"saved for next time:\n\n{error}",
                    parent=dialog,
                )
            dialog.destroy()

        tk.Button(
            button_frame,
            text="Load Rules…",
            command=load_rules_file,
            font=("Segoe UI", 9),
        ).pack(side=tk.LEFT)
        tk.Button(
            button_frame,
            text="Cancel",
            command=dialog.destroy,
            font=("Segoe UI", 9),
        ).pack(side=tk.RIGHT)
        tk.Button(
            button_frame,
            text="Save",
            command=save_and_close,
            font=("Segoe UI", 9, "bold"),
            bg="#27ae60",
            fg="white",
            padx=14,
        ).pack(side=tk.RIGHT, padx=(0, 8))

        prompt_text.focus_set()

    def _build_request(self):
        input_path = self.audio_file_path.get()
        if not input_path:
            messagebox.showwarning("No File", "Please select an audio or video file first.")
            return None

        output_format = self._selected_output_format()
        if not output_format:
            messagebox.showwarning("No Output", "Please select at least one output format.")
            return None

        try:
            validate_input_file(input_path)
        except (FileNotFoundError, ValueError) as error:
            messagebox.showerror("Invalid File", str(error))
            return None

        ffmpeg_path = find_ffmpeg_executable()
        if not ffmpeg_path:
            messagebox.showerror("FFmpeg Required", ffmpeg_missing_message())
            return None

        model_name = self.model_size.get()
        changing_model = self.whisper_model is None or self.loaded_model_name != model_name
        if changing_model and model_name == "large":
            backend = self.compute_backend
            if backend is None:
                try:
                    backend = detect_compute_backend()
                except Exception:
                    backend = None
                else:
                    self.compute_backend = backend
                    self._refresh_model_status()
            if backend is not None and not backend.accelerated:
                should_continue = messagebox.askyesno(
                    "Large Model on CPU",
                    "The installed Whisper/Torch stack will run this model on the CPU. "
                    "Large can take a long time and use substantial memory.\n\n"
                    "Turbo is the recommended fast, high-quality option on this computer.\n\n"
                    "Continue with Large anyway?",
                )
                if not should_continue:
                    return None

        try:
            cache_info = get_model_cache_info(model_name)
        except (OSError, ValueError):
            cache_info = None
        if changing_model and (cache_info is None or not cache_info.is_available):
            cache_detail = ""
            if cache_info is not None and cache_info.state == "incomplete":
                cache_detail = "\n\nAn incomplete cached file was found and must be downloaded again."
            should_continue = messagebox.askokcancel(
                "Model Download Notice",
                f"{MODEL_DOWNLOAD_NOTICE}{cache_detail}\n\nSelected model: {model_name}\n\nContinue?",
            )
            if not should_continue:
                return None

        output_base = generate_output_filename(input_path)
        existing_outputs = find_existing_outputs(output_base, output_format)
        overwrite = False
        if existing_outputs:
            names = "\n".join(f"• {path.name}" for path in existing_outputs)
            overwrite = messagebox.askyesno(
                "Overwrite Existing Files?",
                f"These output files already exist:\n\n{names}\n\nReplace them?",
            )
            if not overwrite:
                return None

        return GenerationRequest(
            input_path=input_path,
            model_name=model_name,
            language_code=LANGUAGE_OPTIONS[self.language.get()],
            subtitle_style=STYLE_LABEL_TO_KEY[self.subtitle_style.get()],
            output_format=output_format,
            output_base=output_base,
            overwrite=overwrite,
            ffmpeg_path=ffmpeg_path,
            initial_prompt=self.initial_prompt,
            carry_initial_prompt=self.carry_initial_prompt,
            corrections=self.correction_rules,
            strip_srt_punctuation=self.strip_srt_punctuation.get(),
        )

    def generate_subtitles(self):
        if self.is_processing:
            return
        request = self._build_request()
        if request is None:
            return

        self.is_processing = True
        self._set_controls_processing(True)
        self.progress_bar.start(10)
        self.worker_thread = threading.Thread(
            target=self.process_audio,
            args=(request,),
            daemon=True,
        )
        self.worker_thread.start()

    def process_audio(self, request: GenerationRequest):
        """Run model work in the background without reading Tk state."""
        try:
            if self.whisper_model is None or self.loaded_model_name != request.model_name:
                try:
                    cache_info = get_model_cache_info(request.model_name)
                except (OSError, ValueError):
                    cache_info = None
                load_source = (
                    "from the local cache"
                    if cache_info is not None and cache_info.is_available
                    else "and downloading it if required"
                )
                self.update_progress(
                    f"Loading Whisper model {request.model_name} {load_source}..."
                )
                if self.whisper_model is not None:
                    self.whisper_model = None
                    self.loaded_model_name = None
                    gc.collect()
                loaded_model = load_whisper_model(request.model_name)
                self.whisper_model = loaded_model
                self.loaded_model_name = request.model_name
                self.ui_events.put(("model_loaded", request.model_name))

            self.update_progress(f"Transcribing: {os.path.basename(request.input_path)}...")
            result = transcribe_file(
                self.whisper_model,
                request.input_path,
                request.language_code,
                ffmpeg_path=request.ffmpeg_path,
                initial_prompt=request.initial_prompt,
                carry_initial_prompt=request.carry_initial_prompt,
            )

            self.update_progress("Generating subtitle files...")
            saved_files = save_subtitles(
                result,
                request.output_base,
                request.output_format,
                request.subtitle_style,
                overwrite=request.overwrite,
                corrections=request.corrections,
                strip_srt_punctuation=request.strip_srt_punctuation,
            )
            quality_report = analyze_caption_quality(
                result["segments"],
                request.subtitle_style,
                request.corrections,
                strip_punctuation=request.strip_srt_punctuation,
            )
            self.update_progress("✓ Subtitle generation completed!")
            self.ui_events.put(("success", (tuple(saved_files), quality_report)))
        except Exception as error:
            error_message = f"Error during transcription: {error}"
            self.update_progress(f"✗ {error_message}")
            self.ui_events.put(("error", error_message))
        finally:
            self.ui_events.put(("complete", None))

    def _set_controls_processing(self, processing):
        button_state = tk.DISABLED if processing else tk.NORMAL
        combo_state = "disabled" if processing else "readonly"
        self.browse_btn.config(state=button_state)
        self.model_combo.config(state=combo_state)
        self.language_combo.config(state=combo_state)
        self.style_combo.config(state=combo_state)
        self.srt_checkbutton.config(state=button_state)
        self.txt_checkbutton.config(state=button_state)
        self.punctuation_checkbutton.config(state=button_state)
        self.terminology_button.config(state=button_state)
        self.generate_btn.config(
            state=tk.DISABLED if processing or not self.audio_file_path.get() else tk.NORMAL
        )

    def update_progress(self, message):
        self.ui_events.put(("progress", message))

    def _drain_ui_events(self):
        """Apply queued worker events from the Tk main thread."""
        try:
            while True:
                event_type, payload = self.ui_events.get_nowait()
                if event_type == "progress":
                    self.progress_label.config(text=payload)
                elif event_type == "success":
                    self.show_success(payload)
                elif event_type == "error":
                    messagebox.showerror("Error", payload)
                elif event_type == "device":
                    self.compute_backend = payload
                    self._refresh_model_status()
                elif event_type == "device_error":
                    self._refresh_model_status()
                    self.model_status.set(
                        f"{self.model_status.get()} • compute device unavailable"
                    )
                elif event_type == "model_loaded":
                    self._refresh_model_status()
                elif event_type == "complete":
                    self.reset_ui()
        except queue.Empty:
            pass

        self.root.after(50, self._drain_ui_events)

    def show_success(self, payload):
        saved_files, quality_report = payload
        file_list = "\n".join(f"✓ {path.name}" for path in saved_files)
        if quality_report.issue_count:
            issue_parts = []
            if quality_report.overlong_line_count:
                issue_parts.append(
                    f"{quality_report.overlong_line_count} overlong line(s)"
                )
            if quality_report.timing_issue_count:
                issue_parts.append(
                    f"{quality_report.timing_issue_count} timing issue(s)"
                )
            if quality_report.long_duration_count:
                issue_parts.append(
                    f"{quality_report.long_duration_count} cue(s) over 7 seconds"
                )
            quality_message = "Review suggested: " + ", ".join(issue_parts)
        else:
            quality_message = (
                f"Quality check: {quality_report.cue_count} cue(s); "
                "no line-length or timing issues found."
            )
        messagebox.showinfo(
            "Success!",
            "Subtitles generated successfully!\n\n"
            f"{quality_message}\n\nSaved files:\n{file_list}",
        )

    def reset_ui(self):
        self.is_processing = False
        self.progress_bar.stop()
        self._set_controls_processing(False)
        self.progress_label.config(text="Ready to process another audio or video file")

    def on_close(self):
        if self.is_processing:
            should_close = messagebox.askyesno(
                "Processing in Progress",
                "Closing now will interrupt the current transcription. Close anyway?",
            )
            if not should_close:
                return
        self.root.destroy()


def ensure_desktop_standard_streams():
    """Keep progress writers usable when Windows starts without a console."""
    missing = [name for name in ("stdout", "stderr") if getattr(sys, name) is None]
    if not missing:
        return
    # Keep the shared sink alive for background jobs throughout the app session.
    sink = open(os.devnull, "w", encoding="utf-8")
    for name in missing:
        setattr(sys, name, sink)


def main():
    ensure_desktop_standard_streams()
    try:
        from tkinterdnd2 import TkinterDnD

        root = TkinterDnD.Tk()
    except ImportError:
        root = tk.Tk()
    SubtitleGeneratorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
