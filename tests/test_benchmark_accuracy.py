import hashlib
import io
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock
from contextlib import redirect_stderr

from scripts import benchmark_accuracy as benchmark


class AccuracyBenchmarkTests(unittest.TestCase):
    def test_word_error_counts_include_substitution_insertion_and_deletion(self):
        report = benchmark.word_errors("one two three", "one too three four")
        self.assertEqual((report["substitutions"], report["deletions"], report["insertions"]), (1, 0, 1))
        self.assertAlmostEqual(report["wer"], 2 / 3)
        report = benchmark.word_errors("one two three", "one three")
        self.assertEqual((report["substitutions"], report["deletions"], report["insertions"]), (0, 1, 0))

    def test_normalization_preserves_code_identifier_underscores(self):
        self.assertEqual(benchmark.word_errors("Hello, WORLD!", "hello world")["wer"], 0)
        self.assertGreater(benchmark.word_errors("calculate_range", "calculate range")["wer"], 0)
        self.assertEqual(benchmark.word_errors("ＡＢＣ", "abc")["wer"], 0)

    def test_empty_reference_has_no_invented_score(self):
        with self.assertRaisesRegex(ValueError, "at least one word"):
            benchmark.word_errors("...", "hypothesis")

    def test_exact_technical_terms_are_case_sensitive_and_boundary_aware(self):
        counts = benchmark.exact_term_counts(
            "TypeError TypeErrorX typeerror TypeError DeliveryVan", "TypeError Delivery Van",
            ["TypeError", "DeliveryVan"],
        )
        self.assertEqual(counts["TypeError"], {"reference": 2, "hypothesis": 1})
        self.assertEqual(counts["DeliveryVan"], {"reference": 1, "hypothesis": 0})

    def test_cached_checkpoint_is_hashed_and_missing_or_corrupt_cache_rejected(self):
        content = b"fake checkpoint for offline unit test"
        digest = hashlib.sha256(content).hexdigest()
        fake_whisper = SimpleNamespace(_MODELS={"base": f"https://example.invalid/{digest}/base.pt"})
        with tempfile.TemporaryDirectory() as directory, mock.patch.dict(os.environ, {"XDG_CACHE_HOME": directory}):
            with self.assertRaises(FileNotFoundError):
                benchmark.verify_cached_model(fake_whisper, "base")
            checkpoint = Path(directory) / "whisper" / "base.pt"
            checkpoint.parent.mkdir()
            checkpoint.write_bytes(content)
            self.assertEqual(benchmark.verify_cached_model(fake_whisper, "base"), (checkpoint, digest))
            checkpoint.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                benchmark.verify_cached_model(fake_whisper, "base")

    def test_scoring_requires_explicit_reference(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            benchmark.build_parser().parse_args(["score", "result.json"])

    def test_whisper_json_transcript_uses_text_field(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.json"
            path.write_text('{"text": "TypeError", "segments": []}', encoding="utf-8")
            self.assertEqual(benchmark.read_transcript(path), "TypeError")
            path.write_text('{"segments": []}', encoding="utf-8")
            with self.assertRaises(ValueError):
                benchmark.read_transcript(path)

    def test_timestamped_files_cannot_produce_misleading_word_scores(self):
        with tempfile.TemporaryDirectory() as directory:
            for name, content in (("subtitle.srt", "1\n00:00:00,000 --> 00:00:01,000\nHello"),
                                  ("subtitle.txt", "[00:00:00,000 --> 00:00:01,000]\nHello")):
                with self.subTest(name=name):
                    path = Path(directory) / name
                    path.write_text(content, encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "plain full transcript"):
                        benchmark.read_transcript(path)


if __name__ == "__main__":
    unittest.main()
