"""Run cached local Whisper trials and score against checked reference text."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import sys
import time
import unicodedata
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def words(text):
    """Case-insensitive Unicode word tokens; underscores remain significant."""
    return re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold())


def word_errors(reference, hypothesis):
    ref, hyp = words(reference), words(hypothesis)
    if not ref:
        raise ValueError("The checked reference must contain at least one word")
    # Tuple: distance, substitutions, deletions, insertions. Ties prefer the
    # diagonal path, then deletion, then insertion.
    previous = [(j, 0, 0, j) for j in range(len(hyp) + 1)]
    for i, expected in enumerate(ref, 1):
        current = [(i, 0, i, 0)]
        for j, actual in enumerate(hyp, 1):
            if expected == actual:
                current.append(previous[j - 1])
            else:
                diagonal, above, left = previous[j - 1], previous[j], current[j - 1]
                current.append(min([
                    (diagonal[0] + 1, diagonal[1] + 1, diagonal[2], diagonal[3]),
                    (above[0] + 1, above[1], above[2] + 1, above[3]),
                    (left[0] + 1, left[1], left[2], left[3] + 1),
                ], key=lambda value: value[0]))
        previous = current
    errors, substitutions, deletions, insertions = previous[-1]
    return {"reference_words": len(ref), "hypothesis_words": len(hyp),
            "substitutions": substitutions, "deletions": deletions,
            "insertions": insertions, "errors": errors, "wer": errors / len(ref)}


def exact_term_counts(reference, hypothesis, terms):
    counts = {}
    for term in dict.fromkeys(terms):
        pattern = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)")
        counts[term] = {"reference": len(pattern.findall(reference)),
                        "hypothesis": len(pattern.findall(hypothesis))}
    return counts


def read_transcript(path):
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() in {".srt", ".vtt"} or re.search(r"(?m)^\[?\d+:\d{2}:\d{2}[,.]\d{3} -->", text):
        raise ValueError("Use a plain full transcript or result.json; timestamped subtitles cannot be scored as words")
    if path.suffix.lower() == ".json":
        result = json.loads(text)
        if not isinstance(result, dict) or not isinstance(result.get("text"), str):
            raise ValueError("Whisper result JSON must contain a string 'text' field")
        return result["text"]
    return text


def write_json(path, payload):
    with Path(path).open("x", encoding="utf-8") as output:
        json.dump(payload, output, ensure_ascii=False, indent=2)
        output.write("\n")


def verify_cached_model(whisper, model_name):
    """Validate Whisper's canonical checkpoint before any model load."""
    url = whisper._MODELS[model_name]
    expected = url.split("/")[-2]
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise RuntimeError("Whisper's model URL does not contain an expected SHA-256")
    cache_root = Path(os.getenv("XDG_CACHE_HOME", str(Path.home() / ".cache"))) / "whisper"
    checkpoint = cache_root / url.rsplit("/", 1)[-1]
    if not checkpoint.is_file():
        raise FileNotFoundError(f"Cached model missing: {checkpoint}. Download it separately in the application first.")
    with checkpoint.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if digest != expected:
        raise ValueError(f"Cached model checksum mismatch: {checkpoint}. Repair the cache separately; this benchmark never downloads models.")
    return checkpoint, digest


def score(args):
    reference = read_transcript(args.reference)
    hypothesis = read_transcript(args.transcript)
    report = word_errors(reference, hypothesis)
    report["normalization"] = "Unicode NFKC, casefold, Unicode word tokens; underscores retained"
    if args.terms:
        terms = [line.strip() for line in Path(args.terms).read_text(encoding="utf-8-sig").splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]
        report["technical_terms_exact_case_sensitive"] = exact_term_counts(reference, hypothesis, terms)
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        write_json(output, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


def run(args):
    from subtitle_core import (configure_ffmpeg_environment, detect_compute_backend,
                               normalize_initial_prompt, save_subtitles,
                               transcribe_file, validate_input_file)
    media = validate_input_file(args.media).resolve()
    prompt = normalize_initial_prompt(args.prompt)
    output = Path(args.output_dir).resolve()
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise FileExistsError("Choose a new or empty benchmark output directory")
    ffmpeg = configure_ffmpeg_environment()
    import torch
    import whisper
    checkpoint, digest = verify_cached_model(whisper, args.model)
    backend = detect_compute_backend()
    output.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    # Retain the canonical model name and alignment heads. Fail closed if the
    # cache disappears or changes after validation; never download in a trial.
    with mock.patch("urllib.request.urlopen", side_effect=RuntimeError(
            "Network downloads are disabled for this benchmark; repair the model cache separately")):
        model = whisper.load_model(args.model, download_root=str(checkpoint.parent))
    model_load_seconds = time.perf_counter() - started
    started = time.perf_counter()
    result = transcribe_file(model, media, args.language, ffmpeg_path=ffmpeg,
                             initial_prompt=prompt)
    transcription_seconds = time.perf_counter() - started
    write_json(output / "result.json", result)
    paths = save_subtitles(result, output / "subtitle", "both", args.style,
                           overwrite=False, strip_srt_punctuation=False)
    metadata = {
        "input": str(media), "model": args.model,
        "checkpoint": str(checkpoint), "checkpoint_sha256": digest,
        "language_requested": args.language, "language_detected": result.get("language"),
        "initial_prompt": prompt, "caption_style": args.style,
        "fp16": False, "word_timestamps": True, "torch_threads": torch.get_num_threads(),
        "backend": asdict(backend), "ffmpeg": ffmpeg,
        "model_load_seconds": model_load_seconds,
        "transcription_seconds": transcription_seconds,
        "packages": {name: version(name) for name in ("openai-whisper", "torch", "numpy")},
        "outputs": [str(path) for path in paths], "accuracy_score": None,
        "accuracy_note": "No accuracy score is inferred. Score separately against a human-checked reference.",
    }
    write_json(output / "metadata.json", metadata)
    print(json.dumps(metadata, ensure_ascii=False, indent=2))
    return metadata


def build_parser():
    from subtitle_core import LANGUAGE_CODES, MODEL_NAMES, SUBTITLE_STYLES
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    trial = commands.add_parser("run", help="Run one cached local Whisper model")
    trial.add_argument("media")
    trial.add_argument("--output-dir", required=True)
    trial.add_argument("--model", choices=MODEL_NAMES, default="base")
    trial.add_argument("--language", choices=("auto", *LANGUAGE_CODES), default="en")
    trial.add_argument("--style", choices=tuple(SUBTITLE_STYLES), default="standard")
    trial.add_argument("--prompt")
    trial.set_defaults(action=run)
    scoring = commands.add_parser("score", help="Score a transcript against checked reference text")
    scoring.add_argument("transcript", help="Plain full transcript or Whisper result.json")
    scoring.add_argument("--reference", required=True, help="Human-checked UTF-8 reference transcript")
    scoring.add_argument("--terms", help="UTF-8 exact technical terms, one per line")
    scoring.add_argument("--output", help="New JSON report path; existing files are protected")
    scoring.set_defaults(action=score)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.action(args)
    except (OSError, ValueError, RuntimeError, ImportError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
