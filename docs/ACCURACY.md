# Measuring subtitle accuracy

Compare the same audio excerpt and checked reference while changing one setting
at a time. The benchmark runs local Whisper, verifies cached checkpoints, and
blocks model downloads. Prepare the model separately through the application.

## Run a cached model

From the repository root with runtime dependencies and FFmpeg available:

```powershell
.\venv\Scripts\python.exe scripts/benchmark_accuracy.py run sample.wav --model base --language en --output-dir output/benchmarks/base
.\venv\Scripts\python.exe scripts/benchmark_accuracy.py run sample.wav --model small --language en --output-dir output/benchmarks/small
.\venv\Scripts\python.exe scripts/benchmark_accuracy.py run sample.wav --model base --language en --prompt "TypeError, DeliveryVan, calculate_range, charging_rate_kw" --output-dir output/benchmarks/base-hints
```

Use a new or empty output directory for every trial. The script verifies SHA-256
against the installed Whisper model mapping and loads the canonical model name,
preserving word-alignment configuration. Missing or corrupt checkpoints fail.

Each trial saves `result.json`, `metadata.json`, SRT, timestamped TXT, and the full
transcript. SRT punctuation is preserved. Metadata records settings, timings,
backend, thread count, package versions, and checkpoint hash. Reports contain local
paths and supplied text; keep benchmark output outside published source.

Timing depends on warm caches, device load, and initialization. Compare repeat
runs under the same conditions. One faster run does not establish a speed advantage.

## Check a reference and score

Listen to the excerpt and prepare a UTF-8 reference containing what was spoken.
Review it independently: another model's transcript is not verified ground truth.
Use the same excerpt in both files and choose consistent written forms for code
identifiers. Keep a separate excerpt to check changes beyond the tuning sample.

```powershell
.\venv\Scripts\python.exe scripts/benchmark_accuracy.py score output/benchmarks/base/result.json --reference reference.txt --terms technical_terms.txt --output output/benchmarks/base/score.json
.\venv\Scripts\python.exe scripts/benchmark_accuracy.py score output/benchmarks/small/subtitle_full.txt --reference reference.txt --terms technical_terms.txt
```

Scoring accepts a plain full transcript or Whisper JSON result. The optional terms
file has one exact technical term per line; blank lines and `#` comments are ignored:

```text
TypeError
DeliveryVan
calculate_range
charging_rate_kw
```

WER is `(substitutions + deletions + insertions) / reference word count`; lower is
better and it can exceed 1. Normalization uses Unicode NFKC, case folding, and
Unicode word tokens. Punctuation separates tokens; underscores remain significant.
Exact term counts are case-sensitive and boundary-aware. They measure occurrences,
not whether each occurrence is correct in context.

No reference means no accuracy score. Two models agreeing does not establish
correctness. Separately inspect meaningful punctuation, identifiers, caption
timing, readability, silence, and omitted or invented speech. Include clear speech,
technical names, accents, pauses, and background noise in a broader benchmark.
