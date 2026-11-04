import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import subtitle_core as core


class CaptionRegressionTests(unittest.TestCase):
    def test_selected_ffmpeg_moves_ahead_of_competing_binary_and_duplicates(self):
        with tempfile.TemporaryDirectory() as temporary:
            chosen = Path(temporary) / "chosen" / "ffmpeg.exe"
            chosen.parent.mkdir()
            chosen.touch()
            competing = str(Path(temporary) / "older")
            original = os.pathsep.join([competing, str(chosen.parent), str(chosen.parent)])
            with mock.patch.dict(os.environ, {"PATH": original}):
                core.configure_ffmpeg_environment(str(chosen))
                self.assertEqual(
                    [Path(entry).resolve() for entry in os.environ["PATH"].split(os.pathsep)],
                    [chosen.parent.resolve(), Path(competing).resolve()],
                )
                first_result = os.environ["PATH"]
                core.configure_ffmpeg_environment(str(chosen))
                self.assertEqual(os.environ["PATH"], first_result)

    def test_speech_pause_splits_captions_without_changing_word_times(self):
        segments = [{"start": 0, "end": 10.5, "text": "Hello world", "words": [
            {"word": " Hello", "start": 0, "end": 0.5},
            {"word": " world", "start": 10, "end": 10.5},
        ]}]
        original = copy.deepcopy(segments)
        cues = core.create_word_segments(segments)
        self.assertEqual(cues, [
            {"start": 0, "end": 0.5, "text": "Hello"},
            {"start": 10, "end": 10.5, "text": "world"},
        ])
        self.assertEqual(segments, original)

    def test_short_pause_keeps_normal_grouping(self):
        segments = [{"words": [
            {"word": " Hello", "start": 0, "end": 0.5},
            {"word": " world", "start": 1, "end": 1.5},
        ]}]
        self.assertEqual(core.create_word_segments(segments), [
            {"start": 0, "end": 1.5, "text": "Hello world"},
        ])

    def test_chinese_and_japanese_tokens_keep_original_boundaries(self):
        for tokens, expected in ((["你", "好", "世界"], "你好世界"),
                                 (["この", "API", "を", "使う"], "このAPIを使う")):
            with self.subTest(expected=expected):
                words = [{"word": token, "start": index, "end": index + 1}
                         for index, token in enumerate(tokens)]
                cues = core.create_word_segments([{"words": words}], 5)
                self.assertEqual(cues[0]["text"], expected)

    def test_explicit_spaces_and_bare_english_tokens_are_retained(self):
        self.assertEqual(core.join_word_texts([
            {"word": "Hello,"}, {"word": "world"}, {"word": "!"},
        ]), "Hello, world!")
        self.assertEqual(core.join_word_texts([
            {"word": "你"}, {"word": " 好"},
        ]), "你 好")

    def test_character_limit_counts_visible_cjk_text(self):
        words = [{"word": token, "start": index, "end": index + 1}
                 for index, token in enumerate("你好世界")]
        cues = core.create_word_segments([{"words": words}], 4, 1, 4)
        self.assertEqual([cue["text"] for cue in cues], ["你好世界"])

    def test_overlapping_long_cue_does_not_hide_later_overlaps_or_duration(self):
        segments = [
            {"start": 0, "end": 1, "text": "one"},
            {"start": 0.5, "end": 10, "text": "two"},
            {"start": 2, "end": 3, "text": "three"},
        ]
        report = core.analyze_caption_quality(segments)
        self.assertEqual(report.timing_issue_count, 2)
        self.assertEqual(report.long_duration_count, 1)

    def test_nonfinite_timing_does_not_prevent_later_quality_checks(self):
        report = core.analyze_caption_quality([
            {"start": float("nan"), "end": 1, "text": "invalid"},
            {"start": 2, "end": 10, "text": "long"},
        ])
        self.assertEqual(report.timing_issue_count, 1)
        self.assertEqual(report.long_duration_count, 1)


if __name__ == "__main__":
    unittest.main()
