"""Shared subtitle-generation logic used by the desktop and CLI entry points."""

from __future__ import annotations

import base64
import importlib.util
import json
import math
import os
import re
import shutil
import sys
import tempfile
import textwrap
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


MODEL_NAMES = ("tiny", "base", "small", "medium", "turbo", "large")
MODEL_CACHE_FILENAMES = {
    "tiny": "tiny.pt",
    "base": "base.pt",
    "small": "small.pt",
    "medium": "medium.pt",
    "turbo": "large-v3-turbo.pt",
    "large": "large-v3.pt",
}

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
LANGUAGE_CODES = tuple(code for code in LANGUAGE_OPTIONS.values() if code)

SUBTITLE_STYLES = {
    "karaoke": {
        "label": "Karaoke (1-2 words)",
        "min": 1,
        "max": 2,
        "max_chars_per_line": 24,
        "max_lines": 1,
    },
    "short": {
        "label": "Short (2-3 words)",
        "min": 2,
        "max": 3,
        "max_chars_per_line": 32,
        "max_lines": 1,
    },
    "standard": {
        "label": "Standard (3-5 words)",
        "min": 3,
        "max": 5,
        "max_chars_per_line": 42,
        "max_lines": 2,
    },
    "reading": {
        "label": "Reading (5-8 words)",
        "min": 5,
        "max": 8,
        "max_chars_per_line": 42,
        "max_lines": 2,
    },
}
STYLE_LABEL_TO_KEY = {
    settings["label"]: style_key
    for style_key, settings in SUBTITLE_STYLES.items()
}

SUPPORTED_EXTENSIONS = {
    ".mp3",
    ".wav",
    ".m4a",
    ".flac",
    ".ogg",
    ".wma",
    ".aac",
    ".mp4",
}
SRT_TEXT_PUNCTUATION = '.,!?;:"()[]{}<>'
FFMPEG_RELATIVE_PATH = os.path.join("vendor", "ffmpeg", "bin", "ffmpeg.exe")
MODEL_DOWNLOAD_NOTICE = (
    "First use of a Whisper model may download model files. "
    "After that, transcription runs locally from the cached model."
)
MAX_INITIAL_PROMPT_CHARS = 1_000
# Whisper reads at most 223 prompt tokens. At 223 or more, repeating the hints in
# every window leaves no room for context and pushes the hints out instead.
MAX_HINT_TOKENS = 222
WHISPER_TOKEN_PATTERN = (
    r"'s|'t|'re|'ve|'m|'ll|'d| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+"
)
TERMINOLOGY_FILENAME = "terminology.json"
MAX_CORRECTION_RULES = 200
CORRECTION_RULE_SEPARATOR = "=>"
MAX_CAPTION_DURATION_SECONDS = 7.0
MAX_WORD_GAP_SECONDS = 1.0


class FFmpegNotFoundError(RuntimeError):
    """Raised when no usable FFmpeg executable can be located."""


class UnsupportedMediaError(ValueError):
    """Raised when an input file has an unsupported extension."""


@dataclass(frozen=True)
class ModelCacheInfo:
    model_name: str
    path: Path
    state: str
    size_bytes: int

    @property
    def is_available(self) -> bool:
        """Whether a non-empty checkpoint is present for checksum validation."""
        return self.state == "present"


@dataclass(frozen=True)
class ComputeBackend:
    device: str
    label: str
    accelerated: bool


@dataclass(frozen=True)
class Terminology:
    """Vocabulary settings remembered by the desktop app between runs."""

    initial_prompt: str | None = None
    carry_initial_prompt: bool = False
    rules_text: str = ""


@dataclass(frozen=True)
class CaptionQualityReport:
    cue_count: int
    overlong_line_count: int
    timing_issue_count: int
    long_duration_count: int

    @property
    def issue_count(self) -> int:
        return (
            self.overlong_line_count
            + self.timing_issue_count
            + self.long_duration_count
        )


def resource_path(relative_path: str) -> str:
    """Return a filesystem path that works from source and PyInstaller builds."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def get_whisper_cache_directory(cache_directory=None) -> Path:
    """Return Whisper's default checkpoint directory or an explicit test path."""
    if cache_directory is not None:
        return Path(cache_directory)
    return Path.home() / ".cache" / "whisper"


def get_model_cache_info(model_name: str, cache_directory=None) -> ModelCacheInfo:
    """Report checkpoint presence without hashing multi-gigabyte files at startup."""
    if model_name not in MODEL_CACHE_FILENAMES:
        raise ValueError(f"Unsupported Whisper model: {model_name}")

    model_path = get_whisper_cache_directory(cache_directory) / MODEL_CACHE_FILENAMES[model_name]
    if not model_path.exists():
        return ModelCacheInfo(model_name, model_path, "missing", 0)
    if not model_path.is_file():
        return ModelCacheInfo(model_name, model_path, "invalid", 0)

    size_bytes = model_path.stat().st_size
    state = "present" if size_bytes > 0 else "incomplete"
    return ModelCacheInfo(model_name, model_path, state, size_bytes)


def detect_compute_backend() -> ComputeBackend:
    """Detect the backend that stock OpenAI Whisper will actually use."""
    import torch

    if torch.cuda.is_available():
        device_name = torch.cuda.get_device_name(0) if torch.cuda.device_count() else "GPU"
        if getattr(torch.version, "hip", None):
            return ComputeBackend("cuda", f"AMD GPU via ROCm: {device_name}", True)
        return ComputeBackend("cuda", f"NVIDIA CUDA: {device_name}", True)
    return ComputeBackend("cpu", "CPU (GPU acceleration unavailable)", False)


def find_ffmpeg_executable() -> str | None:
    """Find an explicit or bundled FFmpeg before falling back to ``PATH``."""
    candidates = []
    configured_path = os.environ.get("AI_SUBTITLE_GENERATOR_FFMPEG")
    if configured_path:
        candidates.append(configured_path)

    candidates.extend(
        [
            resource_path(FFMPEG_RELATIVE_PATH),
            os.path.join(os.path.dirname(sys.executable), FFMPEG_RELATIVE_PATH),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), FFMPEG_RELATIVE_PATH),
        ]
    )

    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return os.path.abspath(candidate)

    return shutil.which("ffmpeg")


def ffmpeg_missing_message() -> str:
    return (
        "Audio and video processing require FFmpeg. This build did not include "
        "bundled FFmpeg and FFmpeg was not found in PATH.\n\n"
        "For release builds, place ffmpeg.exe at vendor\\ffmpeg\\bin\\ffmpeg.exe "
        "before packaging, or install FFmpeg and add it to PATH."
    )


def configure_ffmpeg_environment(ffmpeg_path: str | None = None) -> str:
    """Make the resolved FFmpeg executable discoverable by Whisper.

    The pinned Whisper decoder launches the literal command ``ffmpeg``. Adding
    the bundled executable's directory to ``PATH`` ensures source and frozen
    builds use the same binary.
    """
    resolved_path = ffmpeg_path or find_ffmpeg_executable()
    if not resolved_path or not os.path.isfile(resolved_path):
        raise FFmpegNotFoundError(ffmpeg_missing_message())

    resolved_path = os.path.abspath(resolved_path)
    ffmpeg_directory = os.path.dirname(resolved_path)
    path_entries = [entry for entry in os.environ.get("PATH", "").split(os.pathsep) if entry]
    selected_directory = os.path.normcase(ffmpeg_directory)
    remaining_entries = [
        entry
        for entry in path_entries
        if os.path.normcase(os.path.abspath(entry)) != selected_directory
    ]
    os.environ["PATH"] = os.pathsep.join([ffmpeg_directory, *remaining_entries])

    return resolved_path


def validate_input_file(input_file: str | os.PathLike[str]) -> Path:
    """Validate that an input is a supported, existing regular file."""
    input_path = Path(input_file)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    if not input_path.is_file():
        raise ValueError(f"Input path is not a file: {input_path}")
    if input_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise UnsupportedMediaError(
            f"Unsupported input type '{input_path.suffix or '(none)'}'. "
            f"Supported extensions: {supported}"
        )
    return input_path


def clean_srt_subtitle_text(text: str) -> str:
    """Remove configured edge punctuation from individual SRT words."""
    cleaned_words = [word.strip(SRT_TEXT_PUNCTUATION) for word in text.split()]
    return " ".join(word for word in cleaned_words if word)


def _is_unspaced_character(character: str) -> bool:
    """Recognize Han and Japanese characters whose token boundaries need no space."""
    return any(
        lower <= ord(character) <= upper
        for lower, upper in (
            (0x2E80, 0x9FFF),
            (0xF900, 0xFAFF),
            (0xFF66, 0xFF9F),
            (0x20000, 0x323AF),
        )
    )


def _continues_previous_word(text: str) -> bool:
    """Recognize the later parts of terms such as state-of-the-art, v3.5, and C#.

    Whisper times these parts as separate words and omits their leading space.
    """
    if text[0] in "%#":
        return len(text) == 1 or not text[1].isalnum()
    return len(text) > 1 and text[0] in "-\u2010\u2011/_@&+=.,:" and text[1].isalnum()


def word_text_separator(previous_text: str, following_text: str) -> str:
    """Retain Whisper spacing, with a fallback for bare English word items."""
    if not previous_text or not following_text:
        return ""
    previous, following = previous_text[-1], following_text[0]
    if previous.isspace() or following.isspace():
        return ""
    if _is_unspaced_character(previous) or _is_unspaced_character(following):
        return ""
    if _continues_previous_word(following_text):
        return ""
    if following in ".,!?;:)]}、。！？：；…'’" or previous in "([{‘“'’":
        return ""
    return " "


def join_word_texts(words) -> str:
    """Join timed word items without inserting spaces into Chinese/Japanese text."""
    text = ""
    for word in words:
        word_text = word.get("word", "")
        if not word_text.strip():
            continue
        text += word_text_separator(text, word_text) + word_text
    return text.strip()


def normalize_initial_prompt(prompt: str | None) -> str | None:
    """Normalize and validate optional Whisper vocabulary/context guidance."""
    if prompt is None:
        return None
    normalized = " ".join(str(prompt).split())
    if not normalized:
        return None
    if len(normalized) > MAX_INITIAL_PROMPT_CHARS:
        raise ValueError(
            f"Vocabulary hints cannot exceed {MAX_INITIAL_PROMPT_CHARS} characters"
        )
    return normalized


@lru_cache(maxsize=1)
def _load_hint_encoding():
    """Load Whisper's tokenizer data without importing Whisper and PyTorch."""
    try:
        import tiktoken

        spec = importlib.util.find_spec("whisper")
        if spec is None or not spec.origin:
            return None
        vocabulary_path = Path(spec.origin).parent / "assets" / "multilingual.tiktoken"
        ranks = {}
        for line in vocabulary_path.read_text(encoding="ascii").splitlines():
            if line:
                token, rank = line.split()
                ranks[base64.b64decode(token)] = int(rank)
        return tiktoken.Encoding(
            name="whisper-hints",
            pat_str=WHISPER_TOKEN_PATTERN,
            mergeable_ranks=ranks,
            special_tokens={},
        )
    except (ImportError, OSError, ValueError):
        return None


def count_hint_tokens(prompt: str | None) -> int | None:
    """Count hint tokens as Whisper does, or return None without its tokenizer."""
    normalized = " ".join((prompt or "").split())
    if not normalized:
        return 0
    encoding = _load_hint_encoding()
    if encoding is None:
        return None
    return len(encoding.encode(f" {normalized}", disallowed_special=()))


def load_initial_prompt_file(prompt_file: str | os.PathLike[str]) -> str | None:
    """Load UTF-8 vocabulary/context guidance from a regular file."""
    prompt_path = Path(prompt_file)
    if not prompt_path.is_file():
        raise FileNotFoundError(f"Prompt file not found: {prompt_path}")
    return normalize_initial_prompt(prompt_path.read_text(encoding="utf-8-sig"))


def parse_correction_rules(rules_text: str | None) -> tuple[tuple[str, str], ...]:
    """Parse ``heard phrase => preferred phrase`` rules.

    Empty lines and lines beginning with ``#`` are ignored. Source phrases are
    unique case-insensitively so rule selection remains deterministic.
    """
    if not rules_text or not rules_text.strip():
        return ()

    rules = []
    seen_sources = set()
    for line_number, raw_line in enumerate(rules_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        source, separator, replacement = line.partition(CORRECTION_RULE_SEPARATOR)
        source = source.strip()
        replacement = replacement.strip()
        if not separator or not source or not replacement:
            raise ValueError(
                f"Invalid correction rule on line {line_number}. "
                f"Use: heard phrase {CORRECTION_RULE_SEPARATOR} preferred phrase"
            )

        source_key = source.casefold()
        if source_key in seen_sources:
            raise ValueError(f"Duplicate correction source on line {line_number}: {source}")
        seen_sources.add(source_key)
        rules.append((source, replacement))

        if len(rules) > MAX_CORRECTION_RULES:
            raise ValueError(f"Correction rules cannot exceed {MAX_CORRECTION_RULES}")

    return tuple(rules)


def load_correction_rules(rules_file: str | os.PathLike[str]) -> tuple[tuple[str, str], ...]:
    """Load UTF-8 correction rules from a regular file."""
    rules_path = Path(rules_file)
    if not rules_path.is_file():
        raise FileNotFoundError(f"Correction file not found: {rules_path}")
    return parse_correction_rules(rules_path.read_text(encoding="utf-8-sig"))


def get_terminology_path() -> Path:
    """Return the per-user file that stores the desktop app's terminology."""
    if os.name == "nt":
        base_directory = os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming"
    else:
        base_directory = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base_directory) / "AI Subtitle Generator" / TERMINOLOGY_FILENAME


def load_terminology(terminology_path=None) -> Terminology:
    """Load saved terminology, or empty settings when nothing has been saved."""
    path = Path(terminology_path) if terminology_path else get_terminology_path()
    try:
        content = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return Terminology()

    data = json.loads(content)
    if not isinstance(data, dict):
        raise ValueError("Saved terminology must be a JSON object")
    hints = data.get("vocabulary_hints", "")
    carry_hints = data.get("apply_hints_to_every_window", False)
    rules = data.get("correction_rules", [])
    if (
        not isinstance(hints, str)
        or not isinstance(carry_hints, bool)
        or not isinstance(rules, list)
        or not all(isinstance(rule, str) for rule in rules)
    ):
        raise ValueError("Saved terminology contains values of the wrong type")

    initial_prompt = normalize_initial_prompt(hints)
    rules_text = "\n".join(rules)
    parse_correction_rules(rules_text)
    return Terminology(initial_prompt, carry_hints and bool(initial_prompt), rules_text)


def save_terminology(terminology: Terminology, terminology_path=None) -> Path:
    """Save terminology for later runs, retaining comments in the rules."""
    path = Path(terminology_path) if terminology_path else get_terminology_path()
    data = {
        "vocabulary_hints": terminology.initial_prompt or "",
        "apply_hints_to_every_window": terminology.carry_initial_prompt,
        "correction_rules": terminology.rules_text.splitlines(),
    }
    _write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n", overwrite=True)
    return path


def _correction_source_pattern(source: str) -> str:
    """Match a phrase despite the ways Whisper varies the gaps between words.

    Any gap may be a hyphen. Commas and full stops are accepted only in
    spelled-out names such as ``n is n``, because ``open, AI`` is usually two
    separate phrases.
    """
    parts = source.split()
    is_spelled_out = sum(len(part) == 1 and part.isalnum() for part in parts) >= 2
    gap = r"(?:\s+|\s*[-\u2010\u2011](?=\w))"
    if is_spelled_out:
        gap = r"(?:\s+|\s*[-\u2010\u2011,]\s*|\.(?=\w))"
    return gap.join(re.escape(part) for part in parts)


def _compile_correction_pattern(corrections):
    ordered_rules = sorted(enumerate(corrections), key=lambda item: (-len(item[1][0]), item[0]))
    alternatives, replacements = [], {}
    for index, (_, (source, replacement)) in enumerate(ordered_rules):
        name = f"correction_{index}"
        alternatives.append(f"(?P<{name}>{_correction_source_pattern(source)})")
        replacements[name] = replacement
    return re.compile(rf"(?<!\w)(?:{'|'.join(alternatives)})(?!\w)", re.IGNORECASE), replacements


def apply_corrections(text: str, corrections=()) -> str:
    """Apply longest-first phrase corrections once, without cascading."""
    if not text or not corrections:
        return text
    pattern, replacements = _compile_correction_pattern(corrections)
    return pattern.sub(lambda match: replacements[match.lastgroup], text)


def _correct_timed_word_run(entries, pattern, replacements):
    """Correct exact source spans while preserving surrounding text and timing."""
    source_parts, offsets = [], []
    source_length, previous_text = 0, ""
    for _, word in entries:
        text = word["word"]
        separator = word_text_separator(previous_text, text) if source_parts else ""
        source_parts.extend((separator, text))
        source_length += len(separator)
        offsets.append((source_length, source_length + len(text)))
        source_length += len(text)
        previous_text = text
    source = "".join(source_parts)

    # Coalesce matches sharing a timed word so it is emitted only once.
    groups = []
    first_index = last_index = 0
    for match in pattern.finditer(source):
        while offsets[first_index][1] <= match.start():
            first_index += 1
        last_index = max(last_index, first_index)
        while last_index + 1 < len(entries) and offsets[last_index + 1][0] < match.end():
            last_index += 1
        if groups and first_index <= groups[-1][1]:
            groups[-1][1] = last_index
            groups[-1][2].append(match)
        else:
            groups.append([first_index, last_index, [match]])

    corrected, word_index = [], 0
    for first_index, last_index, matches in groups:
        corrected.extend(entries[word_index:first_index])
        offset = offsets[first_index][0]
        parts = []
        for match in matches:
            parts.extend((source[offset:match.start()], replacements[match.lastgroup]))
            offset = match.end()
        parts.append(source[offset:offsets[last_index][1]])
        owner, first_word = entries[first_index]
        word = dict(first_word)
        word["word"] = "".join(parts)
        if last_index != first_index:
            word["end"] = entries[last_index][1]["end"]
        corrected.append((owner, word))
        word_index = last_index + 1
    corrected.extend(entries[word_index:])
    return corrected


def _correction_word_timing(word):
    try:
        start, end = float(word["start"]), float(word["end"])
    except (KeyError, TypeError, ValueError):
        return None
    if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end < start:
        return None
    return start, end


def apply_corrections_to_segments(segments, corrections=()):
    """Correct nearby timed phrases, including across Whisper segment boundaries.

    Long pauses and untimed fallback segments are barriers. Each matched span
    becomes one timed term owned by its first segment, preserving punctuation.
    """
    if not corrections:
        return segments
    pattern, replacements = _compile_correction_pattern(corrections)
    corrected_segments, timed_indices, run = [], [], []
    previous_timing = None

    def flush_run():
        for owner, word in _correct_timed_word_run(run, pattern, replacements):
            corrected_segments[owner]["words"].append(word)
        run.clear()

    for owner, segment in enumerate(segments):
        words = [dict(word) for word in segment.get("words", []) if word.get("word", "").strip()]
        corrected_segment = dict(segment)
        corrected_segments.append(corrected_segment)
        if not words:
            flush_run()
            previous_timing = None
            corrected_segment["text"] = apply_corrections(segment.get("text", ""), corrections)
            continue
        corrected_segment["words"] = []
        timed_indices.append(owner)
        for word in words:
            timing = _correction_word_timing(word)
            if timing is None:
                flush_run()
                run.append((owner, word))
                flush_run()
            else:
                if previous_timing is not None and not (
                    -0.001 <= timing[0] - previous_timing[1] <= MAX_WORD_GAP_SECONDS
                ):
                    flush_run()
                run.append((owner, word))
            previous_timing = timing
    flush_run()
    for owner in timed_indices:
        segment = corrected_segments[owner]
        segment["text"] = join_word_texts(segment["words"])
    return corrected_segments


def _balanced_group_sizes(word_count: int, max_words: int) -> list[int]:
    """Split a word count into groups that stay balanced and under the maximum."""
    group_count = max(1, math.ceil(word_count / max_words))
    base_size, extra_words = divmod(word_count, group_count)
    return [base_size + (1 if index < extra_words else 0) for index in range(group_count)]


def _split_word_group_by_character_limit(word_group, character_limit: int):
    """Split a timestamped word group at word boundaries when it is too wide."""
    groups = []
    current_group = []
    for word_info in word_group:
        candidate_length = len(join_word_texts([*current_group, word_info]))
        if current_group and candidate_length > character_limit:
            groups.append(current_group)
            current_group = []
        current_group.append(word_info)
    if current_group:
        groups.append(current_group)
    return groups


def _split_words_at_speech_gaps(words):
    """Keep future words out of captions that span a substantial speech pause."""
    runs = []
    current_run = []
    for word in words:
        if current_run:
            try:
                previous_end = float(current_run[-1]["end"])
                next_start = float(word["start"])
            except (KeyError, TypeError, ValueError):
                has_gap = False
            else:
                has_gap = (
                    math.isfinite(previous_end)
                    and math.isfinite(next_start)
                    and next_start - previous_end > MAX_WORD_GAP_SECONDS
                )
            if has_gap:
                runs.append(current_run)
                current_run = []
        current_run.append(word)
    if current_run:
        runs.append(current_run)
    return runs


def _merge_word_continuations(words):
    """Keep each hyphenated or similarly joined term together as one timed word."""
    merged = []
    for word in words:
        if merged and _continues_previous_word(word["word"]):
            combined = dict(merged[-1])
            combined["word"] += word["word"]
            combined["end"] = word.get("end", combined.get("end"))
            merged[-1] = combined
        else:
            merged.append(word)
    return merged


def create_word_segments(
    segments,
    max_words_per_segment: int = 2,
    min_words_per_segment: int = 1,
    max_characters_per_segment: int | None = None,
):
    """Create balanced subtitle segments using Whisper word timestamps."""
    if min_words_per_segment < 1:
        raise ValueError("min_words_per_segment must be at least 1")
    if max_words_per_segment < min_words_per_segment:
        raise ValueError("max_words_per_segment must be at least the minimum")
    if max_characters_per_segment is not None and max_characters_per_segment < 1:
        raise ValueError("max_characters_per_segment must be at least 1")

    new_segments = []
    for segment in segments:
        words = [word for word in segment.get("words", []) if word.get("word", "").strip()]
        if not words:
            if segment.get("text", "").strip():
                new_segments.append(segment)
            continue

        for word_run in _split_words_at_speech_gaps(words):
            word_run = _merge_word_continuations(word_run)
            group_sizes = _balanced_group_sizes(len(word_run), max_words_per_segment)
            word_offset = 0
            for group_size in group_sizes:
                word_group = word_run[word_offset : word_offset + group_size]
                word_offset += group_size

                if max_characters_per_segment is not None:
                    character_groups = _split_word_group_by_character_limit(
                        word_group,
                        max_characters_per_segment,
                    )
                else:
                    character_groups = [word_group]

                for character_group in character_groups:
                    start = character_group[0].get("start")
                    end = character_group[-1].get("end")
                    if start is None:
                        start = segment.get("start", 0.0)
                    if end is None:
                        end = segment.get("end", start)

                    new_segments.append(
                        {
                            "start": start,
                            "end": end,
                            "text": join_word_texts(character_group),
                        }
                    )

    return new_segments


def format_timestamp(seconds: float) -> str:
    """Convert non-negative seconds to an SRT timestamp without 24-hour wrapping."""
    seconds = float(seconds)
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("Timestamp seconds must be a finite, non-negative number")

    total_milliseconds = int(seconds * 1000 + 0.5)
    hours, remainder = divmod(total_milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, milliseconds = divmod(remainder, 1_000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{milliseconds:03d}"


def get_subtitle_style_limits(subtitle_style: str):
    """Return min/max word settings for a style key."""
    return SUBTITLE_STYLES.get(subtitle_style, SUBTITLE_STYLES["karaoke"])


def _normalize_segment_timing(segment) -> tuple[float, float]:
    start = max(0.0, float(segment["start"]))
    end = max(start + 0.001, float(segment["end"]))
    return start, end


def wrap_caption_text(text: str, max_characters_per_line: int, max_lines: int) -> str:
    """Wrap caption text at word boundaries without splitting long terms."""
    text = " ".join(text.split())
    if not text or max_lines <= 1 or len(text) <= max_characters_per_line:
        return text

    lines = textwrap.wrap(
        text,
        width=max_characters_per_line,
        break_long_words=False,
        break_on_hyphens=False,
    )
    if len(lines) <= max_lines:
        return "\n".join(lines)

    visible_lines = lines[: max_lines - 1]
    visible_lines.append(" ".join(lines[max_lines - 1 :]))
    return "\n".join(visible_lines)


def _prepare_caption_segments(segments, subtitle_style: str, corrections=()):
    limits = get_subtitle_style_limits(subtitle_style)
    corrected_segments = apply_corrections_to_segments(segments, corrections)
    word_segments = create_word_segments(
        corrected_segments,
        limits["max"],
        limits["min"],
        limits["max_chars_per_line"] * limits["max_lines"],
    )
    return limits, word_segments


def analyze_caption_quality(
    segments,
    subtitle_style: str = "karaoke",
    corrections=(),
    *,
    strip_punctuation: bool = True,
) -> CaptionQualityReport:
    """Report layout and timing concerns without changing Whisper timestamps."""
    limits, word_segments = _prepare_caption_segments(
        segments,
        subtitle_style,
        corrections,
    )
    cue_count = 0
    overlong_line_count = 0
    timing_issue_count = 0
    long_duration_count = 0
    previous_end = None

    for segment in word_segments:
        text = segment.get("text", "").strip()
        if strip_punctuation:
            text = clean_srt_subtitle_text(text)
        text = wrap_caption_text(
            text,
            limits["max_chars_per_line"],
            limits["max_lines"],
        )
        if not text:
            continue
        cue_count += 1
        overlong_line_count += sum(
            len(line) > limits["max_chars_per_line"] for line in text.splitlines()
        )

        try:
            start = float(segment["start"])
            end = float(segment["end"])
        except (KeyError, TypeError, ValueError):
            timing_issue_count += 1
            continue
        if not math.isfinite(start) or not math.isfinite(end):
            timing_issue_count += 1
            continue
        if (
            start < 0
            or end <= start
            or (previous_end is not None and start < previous_end - 0.001)
        ):
            timing_issue_count += 1

        if end > start:
            if end - start > MAX_CAPTION_DURATION_SECONDS:
                long_duration_count += 1
            previous_end = end if previous_end is None else max(previous_end, end)

    return CaptionQualityReport(
        cue_count=cue_count,
        overlong_line_count=overlong_line_count,
        timing_issue_count=timing_issue_count,
        long_duration_count=long_duration_count,
    )


def generate_srt_subtitles(
    segments,
    subtitle_style: str = "karaoke",
    corrections=(),
    *,
    strip_punctuation: bool = True,
) -> str:
    """Generate SRT content using the selected subtitle style."""
    limits, word_segments = _prepare_caption_segments(
        segments,
        subtitle_style,
        corrections,
    )

    cues = []
    for segment in word_segments:
        text = segment["text"].strip()
        if strip_punctuation:
            text = clean_srt_subtitle_text(text)
        text = wrap_caption_text(
            text,
            limits["max_chars_per_line"],
            limits["max_lines"],
        )
        if not text:
            continue
        start, end = _normalize_segment_timing(segment)
        cues.append((format_timestamp(start), format_timestamp(end), text))

    lines = []
    for cue_number, (start, end, text) in enumerate(cues, start=1):
        lines.extend([str(cue_number), f"{start} --> {end}", text, ""])
    return "\n".join(lines)


def generate_plain_text_subtitles(
    segments,
    subtitle_style: str = "karaoke",
    corrections=(),
) -> str:
    """Generate timestamped plain-text content using the selected style."""
    limits, word_segments = _prepare_caption_segments(
        segments,
        subtitle_style,
        corrections,
    )

    lines = []
    for segment in word_segments:
        text = wrap_caption_text(
            segment["text"],
            limits["max_chars_per_line"],
            limits["max_lines"],
        )
        if not text:
            continue
        start, end = _normalize_segment_timing(segment)
        lines.extend(
            [
                f"[{format_timestamp(start)} --> {format_timestamp(end)}]",
                text,
                "",
            ]
        )
    return "\n".join(lines)


def generate_output_filename(input_file_path: str | os.PathLike[str]) -> str:
    """Generate a non-truncated output base beside the input file."""
    input_path = Path(input_file_path)
    return str(input_path.with_name(f"{input_path.stem}_subtitle"))


def get_output_paths(output_base_path, output_format: str = "both") -> list[Path]:
    """Return every file that a save operation will create."""
    if output_format not in {"srt", "txt", "both"}:
        raise ValueError(f"Unsupported output format: {output_format}")

    output_base = Path(output_base_path)
    output_paths = []
    if output_format in {"srt", "both"}:
        output_paths.append(Path(f"{output_base}.srt"))
    if output_format in {"txt", "both"}:
        output_paths.append(Path(f"{output_base}.txt"))
    output_paths.append(Path(f"{output_base}_full.txt"))
    return output_paths


def find_existing_outputs(output_base_path, output_format: str = "both") -> list[Path]:
    """Return output targets that already exist."""
    return [path for path in get_output_paths(output_base_path, output_format) if path.exists()]


def _write_text(path: Path, content: str, overwrite: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not overwrite:
        with path.open("x", encoding="utf-8", newline="\n") as output_file:
            output_file.write(content)
        return

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            prefix=f".{path.name}.",
            suffix=".tmp",
            dir=path.parent,
            delete=False,
        ) as temporary_file:
            temporary_file.write(content)
            temporary_path = Path(temporary_file.name)
        os.replace(temporary_path, path)
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def _correct_full_transcript(result, corrections) -> str:
    """Use timed correction barriers when words faithfully represent the transcript."""
    text = result["text"]
    if not corrections:
        return text.strip()
    segments = result["segments"]
    normalize = lambda value: " ".join(value.split())
    segment_text = join_word_texts([{"word": segment.get("text", "")} for segment in segments])
    faithful = segments and normalize(segment_text) == normalize(text) and all(
        not segment.get("words")
        or normalize(join_word_texts(segment["words"])) == normalize(segment.get("text", ""))
        for segment in segments
    )
    if faithful:
        corrected = apply_corrections_to_segments(segments, corrections)
        words = []
        for segment in corrected:
            if segment.get("words"):
                words.extend(segment["words"])
            else:
                words.append({"word": segment.get("text", "")})
        return join_word_texts(words)
    # Never discard transcript words when external/incomplete timing data differs.
    return apply_corrections(text, corrections).strip()


def save_subtitles(
    result,
    output_base_path,
    output_format: str = "both",
    subtitle_style: str = "karaoke",
    *,
    overwrite: bool = False,
    corrections=(),
    strip_srt_punctuation: bool = True,
) -> list[Path]:
    """Save requested subtitle formats and the full transcript."""
    output_paths = get_output_paths(output_base_path, output_format)
    existing_paths = [path for path in output_paths if path.exists()]
    if existing_paths and not overwrite:
        existing_list = ", ".join(str(path) for path in existing_paths)
        raise FileExistsError(f"Output file already exists: {existing_list}")

    segments = result["segments"]
    contents = []
    if output_format in {"srt", "both"}:
        contents.append(
            generate_srt_subtitles(
                segments,
                subtitle_style,
                corrections,
                strip_punctuation=strip_srt_punctuation,
            )
        )
    if output_format in {"txt", "both"}:
        contents.append(generate_plain_text_subtitles(segments, subtitle_style, corrections))
    contents.append(_correct_full_transcript(result, corrections))

    for output_path, content in zip(output_paths, contents):
        _write_text(output_path, content, overwrite)
    return output_paths


def load_whisper_model(model_name: str):
    """Load Whisper lazily so non-transcription operations stay lightweight."""
    if model_name not in MODEL_NAMES:
        raise ValueError(f"Unsupported Whisper model: {model_name}")
    import whisper

    return whisper.load_model(model_name)


def transcribe_file(
    model,
    input_file,
    language: str | None = None,
    *,
    verbose: bool = False,
    ffmpeg_path: str | None = None,
    initial_prompt: str | None = None,
    carry_initial_prompt: bool = False,
):
    """Transcribe a validated media file with word-level timestamps."""
    input_path = validate_input_file(input_file)
    configure_ffmpeg_environment(ffmpeg_path)

    if language == "auto":
        language = None
    if language is not None and language not in LANGUAGE_CODES:
        raise ValueError(f"Unsupported language code: {language}")

    initial_prompt = normalize_initial_prompt(initial_prompt)
    if carry_initial_prompt and not initial_prompt:
        raise ValueError("Carrying vocabulary hints requires a non-empty prompt")

    options = {"verbose": verbose, "fp16": False, "word_timestamps": True}
    if language:
        options["language"] = language
    if initial_prompt:
        options["initial_prompt"] = initial_prompt
        options["carry_initial_prompt"] = carry_initial_prompt
    return model.transcribe(str(input_path), **options)
