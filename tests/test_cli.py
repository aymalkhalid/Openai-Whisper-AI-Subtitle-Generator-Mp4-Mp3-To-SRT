import os
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest import mock

import main


class CommandLineTests(unittest.TestCase):
    def test_parser_exposes_turbo_and_srt_punctuation_control(self):
        args = main.build_parser().parse_args(
            ["sample.wav", "--model", "turbo", "--keep-srt-punctuation"]
        )
        self.assertEqual(args.model, "turbo")
        self.assertTrue(args.keep_srt_punctuation)

    def test_parser_exposes_force_flag(self):
        args = main.build_parser().parse_args(["sample.wav", "--force"])
        self.assertTrue(args.force)

    def test_prompt_and_prompt_file_are_mutually_exclusive(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main.build_parser().parse_args(
                ["sample.wav", "--prompt", "OpenAI", "--prompt-file", "prompt.txt"]
            )

    def test_carry_prompt_is_validated_before_model_loading(self):
        with tempfile.TemporaryDirectory() as temp_directory:
            input_path = Path(temp_directory) / "sample.wav"
            input_path.touch()
            args = main.build_parser().parse_args([str(input_path), "--carry-prompt"])

            with mock.patch.object(main, "load_whisper_model") as load_model:
                with self.assertRaises(ValueError):
                    main.run(args)

            load_model.assert_not_called()

    def test_existing_output_stops_before_model_loading(self):
        with tempfile.TemporaryDirectory() as temp_directory:
            temp_path = Path(temp_directory)
            input_path = temp_path / "sample.wav"
            ffmpeg_path = temp_path / "ffmpeg.exe"
            input_path.touch()
            ffmpeg_path.touch()
            (temp_path / "sample_subtitle.srt").touch()
            args = main.build_parser().parse_args([str(input_path), "--format", "srt"])

            with mock.patch.dict(
                os.environ,
                {"AI_SUBTITLE_GENERATOR_FFMPEG": str(ffmpeg_path)},
                clear=False,
            ), mock.patch.object(main, "load_whisper_model") as load_model:
                with self.assertRaises(FileExistsError):
                    main.run(args)

            load_model.assert_not_called()

    def test_run_uses_mocked_model_and_saves_requested_outputs(self):
        fake_model = mock.Mock()
        fake_model.transcribe.return_value = {
            "text": "hello world",
            "segments": [
                {
                    "start": 0.0,
                    "end": 1.0,
                    "text": "hello world",
                    "words": [
                        {"word": " hello", "start": 0.0, "end": 0.5},
                        {"word": " world", "start": 0.5, "end": 1.0},
                    ],
                }
            ],
        }

        with tempfile.TemporaryDirectory() as temp_directory:
            temp_path = Path(temp_directory)
            input_path = temp_path / "sample.wav"
            ffmpeg_path = temp_path / "ffmpeg.exe"
            input_path.touch()
            ffmpeg_path.touch()
            args = main.build_parser().parse_args([str(input_path), "--format", "srt"])

            with mock.patch.dict(
                os.environ,
                {"AI_SUBTITLE_GENERATOR_FFMPEG": str(ffmpeg_path)},
                clear=False,
            ), mock.patch.object(main, "load_whisper_model", return_value=fake_model):
                saved_paths = main.run(args)

            self.assertEqual(
                [path.name for path in saved_paths],
                ["sample_subtitle.srt", "sample_subtitle_full.txt"],
            )
            self.assertIn("hello world", saved_paths[0].read_text(encoding="utf-8"))

    def test_run_passes_prompt_and_applies_correction_file(self):
        fake_model = mock.Mock()
        fake_model.transcribe.return_value = {
            "text": "A mall uses open ai",
            "segments": [
                {
                    "start": 0.0,
                    "end": 1.0,
                    "text": "A mall uses open ai",
                    "words": [],
                }
            ],
        }

        with tempfile.TemporaryDirectory() as temp_directory:
            temp_path = Path(temp_directory)
            input_path = temp_path / "sample.wav"
            ffmpeg_path = temp_path / "ffmpeg.exe"
            corrections_path = temp_path / "corrections.txt"
            input_path.touch()
            ffmpeg_path.touch()
            corrections_path.write_text(
                "A mall => Aymal\nopen ai => OpenAI",
                encoding="utf-8",
            )
            args = main.build_parser().parse_args(
                [
                    str(input_path),
                    "--format",
                    "srt",
                    "--prompt",
                    "Aymal, OpenAI",
                    "--carry-prompt",
                    "--corrections",
                    str(corrections_path),
                ]
            )

            with mock.patch.dict(
                os.environ,
                {"AI_SUBTITLE_GENERATOR_FFMPEG": str(ffmpeg_path)},
                clear=False,
            ), mock.patch.object(main, "load_whisper_model", return_value=fake_model):
                saved_paths = main.run(args)

            srt_text = saved_paths[0].read_text(encoding="utf-8")

        self.assertIn("Aymal uses OpenAI", srt_text)
        fake_model.transcribe.assert_called_once_with(
            str(input_path),
            verbose=True,
            fp16=False,
            word_timestamps=True,
            initial_prompt="Aymal, OpenAI",
            carry_initial_prompt=True,
        )


if __name__ == "__main__":
    unittest.main()
