import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import subtitle_core as core


def make_words(count):
    return [
        {"word": f" word{index}", "start": float(index), "end": float(index + 1)}
        for index in range(count)
    ]


class SubtitleCoreTests(unittest.TestCase):
    def test_model_cache_status_distinguishes_present_missing_and_incomplete(self):
        with tempfile.TemporaryDirectory() as temp_directory:
            cache_path = Path(temp_directory)
            (cache_path / "small.pt").write_bytes(b"checkpoint")
            (cache_path / "medium.pt").touch()

            self.assertEqual(
                core.get_model_cache_info("small", cache_path).state,
                "present",
            )
            self.assertEqual(
                core.get_model_cache_info("medium", cache_path).state,
                "incomplete",
            )
            self.assertEqual(
                core.get_model_cache_info("turbo", cache_path).state,
                "missing",
            )

    def test_turbo_is_a_supported_model(self):
        self.assertIn("turbo", core.MODEL_NAMES)
        self.assertEqual(
            core.MODEL_CACHE_FILENAMES["turbo"],
            "large-v3-turbo.pt",
        )

    def test_standard_style_wraps_long_captions_to_two_lines(self):
        words = [
            {"word": f" {word}", "start": index * 0.2, "end": (index + 1) * 0.2}
            for index, word in enumerate(
                ["accurate", "captions", "should", "remain", "comfortable"]
            )
        ]
        segments = [{"start": 0.0, "end": 1.0, "text": "", "words": words}]
        srt = core.generate_srt_subtitles(segments, "standard")
        cue_text = srt.splitlines()[2:]

        self.assertGreaterEqual(len([line for line in cue_text if line]), 2)
        self.assertTrue(
            all(
                len(line) <= core.SUBTITLE_STYLES["standard"]["max_chars_per_line"]
                for line in cue_text
                if line
            )
        )

    def test_srt_can_keep_spoken_punctuation(self):
        segment = {"start": 0.0, "end": 1.0, "text": "Hello, world!", "words": []}
        cleaned = core.generate_srt_subtitles([segment])
        preserved = core.generate_srt_subtitles([segment], strip_punctuation=False)

        self.assertIn("Hello world", cleaned)
        self.assertIn("Hello, world!", preserved)

    def test_quality_report_flags_layout_duration_and_overlap_without_retiming(self):
        segments = [
            {
                "start": 0.0,
                "end": 8.0,
                "text": "This fallback caption is intentionally much too long " * 3,
                "words": [],
            },
            {"start": 7.5, "end": 9.0, "text": "overlap", "words": []},
        ]
        report = core.analyze_caption_quality(segments, "standard")

        self.assertEqual(report.cue_count, 2)
        self.assertGreater(report.overlong_line_count, 0)
        self.assertEqual(report.long_duration_count, 1)
        self.assertEqual(report.timing_issue_count, 1)
        self.assertEqual(segments[0]["end"], 8.0)

    def test_initial_prompt_is_normalized_and_length_limited(self):
        self.assertEqual(
            core.normalize_initial_prompt("  Aymal\n  GoHighLevel  "),
            "Aymal GoHighLevel",
        )
        self.assertIsNone(core.normalize_initial_prompt("  \n "))
        with self.assertRaises(ValueError):
            core.normalize_initial_prompt("x" * (core.MAX_INITIAL_PROMPT_CHARS + 1))

    def test_prompt_file_is_loaded_as_utf8(self):
        with tempfile.TemporaryDirectory() as temp_directory:
            prompt_path = Path(temp_directory) / "prompt.txt"
            prompt_path.write_text("Aymal Khalid Khan, اردو", encoding="utf-8-sig")
            self.assertEqual(
                core.load_initial_prompt_file(prompt_path),
                "Aymal Khalid Khan, اردو",
            )

    def test_correction_rules_parse_comments_and_reject_duplicates(self):
        rules = core.parse_correction_rules(
            "# preferred spellings\ngo high level => GoHighLevel\nopen ai => OpenAI"
        )
        self.assertEqual(
            rules,
            (("go high level", "GoHighLevel"), ("open ai", "OpenAI")),
        )
        with self.assertRaises(ValueError):
            core.parse_correction_rules("open ai => OpenAI\nOPEN AI => Open-AI")

    def test_corrections_are_phrase_aware_longest_first_and_non_cascading(self):
        rules = (
            ("go high", "GoHigh"),
            ("go high level", "GoHighLevel"),
            ("GoHighLevel", "should-not-cascade"),
        )
        corrected = core.apply_corrections(
            "Use GO HIGH LEVEL, not logo high level.",
            rules,
        )
        self.assertEqual(corrected, "Use GoHighLevel, not logo high level.")

    def test_multiword_correction_happens_before_karaoke_regrouping(self):
        segments = [
            {
                "start": 0.0,
                "end": 2.0,
                "text": "go high level works",
                "words": [
                    {"word": " go", "start": 0.0, "end": 0.4},
                    {"word": " high", "start": 0.4, "end": 0.8},
                    {"word": " level", "start": 0.8, "end": 1.2},
                    {"word": " works", "start": 1.2, "end": 2.0},
                ],
            }
        ]
        rules = core.parse_correction_rules("go high level => GoHighLevel")
        srt = core.generate_srt_subtitles(segments, "karaoke", rules)
        self.assertIn("GoHighLevel works", srt)
        self.assertNotIn("go high\n", srt.casefold())

    def test_timestamp_does_not_wrap_after_24_hours(self):
        self.assertEqual(core.format_timestamp(86_401.25), "24:00:01,250")

    def test_timestamp_rejects_negative_values(self):
        with self.assertRaises(ValueError):
            core.format_timestamp(-0.1)

    def test_srt_text_cleanup_preserves_apostrophes(self):
        self.assertEqual(
            core.clean_srt_subtitle_text("Hello, don't stop..."),
            "Hello don't stop",
        )

    def test_balanced_reading_groups_avoid_a_short_final_group_when_possible(self):
        segments = [
            {"start": 0.0, "end": 17.0, "text": "words", "words": make_words(17)}
        ]
        result = core.create_word_segments(segments, max_words_per_segment=8, min_words_per_segment=5)
        self.assertEqual([len(segment["text"].split()) for segment in result], [6, 6, 5])

    def test_segment_without_word_timestamps_is_preserved(self):
        segment = {"start": 0.0, "end": 2.0, "text": "fallback text"}
        self.assertEqual(core.create_word_segments([segment]), [segment])

    def test_output_name_uses_the_complete_input_stem(self):
        first = core.generate_output_filename(Path("media") / "audio_one.mp3")
        second = core.generate_output_filename(Path("media") / "audio_two.mp3")
        self.assertTrue(first.endswith(os.path.join("media", "audio_one_subtitle")))
        self.assertTrue(second.endswith(os.path.join("media", "audio_two_subtitle")))
        self.assertNotEqual(first, second)

    def test_save_refuses_to_overwrite_by_default(self):
        result = {"text": "full transcript", "segments": []}
        with tempfile.TemporaryDirectory() as temp_directory:
            output_base = Path(temp_directory) / "nested" / "sample_subtitle"
            saved_paths = core.save_subtitles(result, output_base, "both")
            self.assertEqual(len(saved_paths), 3)
            with self.assertRaises(FileExistsError):
                core.save_subtitles(result, output_base, "both")

    def test_save_applies_corrections_to_every_text_output(self):
        result = {
            "text": "we use open ai",
            "segments": [{"start": 0.0, "end": 1.0, "text": "open ai", "words": []}],
        }
        corrections = core.parse_correction_rules("open ai => OpenAI")
        with tempfile.TemporaryDirectory() as temp_directory:
            output_base = Path(temp_directory) / "sample_subtitle"
            saved_paths = core.save_subtitles(
                result,
                output_base,
                "both",
                corrections=corrections,
            )
            contents = [path.read_text(encoding="utf-8") for path in saved_paths]

        self.assertTrue(all("OpenAI" in content for content in contents))
        self.assertTrue(all("open ai" not in content for content in contents))

    def test_srt_skips_empty_cues_after_cleanup(self):
        segments = [
            {"start": 0.0, "end": 1.0, "text": "...", "words": []},
            {"start": 1.0, "end": 2.0, "text": "Hello!", "words": []},
        ]
        srt = core.generate_srt_subtitles(segments)
        self.assertNotIn("...", srt)
        self.assertIn("Hello", srt)
        self.assertTrue(srt.startswith("1\n"))

    def test_srt_repairs_zero_length_cues(self):
        segments = [{"start": 2.0, "end": 2.0, "text": "Hello", "words": []}]
        srt = core.generate_srt_subtitles(segments)
        self.assertIn("00:00:02,000 --> 00:00:02,001", srt)

    def test_configure_ffmpeg_prepends_bundled_directory_for_whisper(self):
        with tempfile.TemporaryDirectory() as temp_directory:
            ffmpeg_path = Path(temp_directory) / "ffmpeg.exe"
            ffmpeg_path.touch()
            with mock.patch.dict(os.environ, {"PATH": ""}, clear=False):
                configured = core.configure_ffmpeg_environment(str(ffmpeg_path))
                self.assertTrue(Path(configured).samefile(ffmpeg_path))
                self.assertEqual(Path(os.environ["PATH"]).resolve(), ffmpeg_path.parent.resolve())

    def test_transcribe_file_uses_word_timestamps_without_importing_whisper(self):
        fake_model = mock.Mock()
        fake_model.transcribe.return_value = {"text": "ok", "segments": []}
        with tempfile.TemporaryDirectory() as temp_directory:
            temp_path = Path(temp_directory)
            input_path = temp_path / "sample.wav"
            ffmpeg_path = temp_path / "ffmpeg.exe"
            input_path.touch()
            ffmpeg_path.touch()

            result = core.transcribe_file(
                fake_model,
                input_path,
                "en",
                ffmpeg_path=str(ffmpeg_path),
            )

        self.assertEqual(result["text"], "ok")
        fake_model.transcribe.assert_called_once_with(
            str(input_path),
            verbose=False,
            fp16=False,
            word_timestamps=True,
            language="en",
        )

    def test_transcribe_file_passes_vocabulary_hints_to_whisper(self):
        fake_model = mock.Mock()
        fake_model.transcribe.return_value = {"text": "ok", "segments": []}
        with tempfile.TemporaryDirectory() as temp_directory:
            temp_path = Path(temp_directory)
            input_path = temp_path / "sample.wav"
            ffmpeg_path = temp_path / "ffmpeg.exe"
            input_path.touch()
            ffmpeg_path.touch()

            core.transcribe_file(
                fake_model,
                input_path,
                ffmpeg_path=str(ffmpeg_path),
                initial_prompt="  Aymal,  GoHighLevel ",
                carry_initial_prompt=True,
            )

        fake_model.transcribe.assert_called_once_with(
            str(input_path),
            verbose=False,
            fp16=False,
            word_timestamps=True,
            initial_prompt="Aymal, GoHighLevel",
            carry_initial_prompt=True,
        )

    def test_carry_prompt_requires_vocabulary_hints(self):
        fake_model = mock.Mock()
        with tempfile.TemporaryDirectory() as temp_directory:
            temp_path = Path(temp_directory)
            input_path = temp_path / "sample.wav"
            ffmpeg_path = temp_path / "ffmpeg.exe"
            input_path.touch()
            ffmpeg_path.touch()
            with self.assertRaises(ValueError):
                core.transcribe_file(
                    fake_model,
                    input_path,
                    ffmpeg_path=str(ffmpeg_path),
                    carry_initial_prompt=True,
                )


if __name__ == "__main__":
    unittest.main()
