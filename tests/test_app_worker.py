import queue
import unittest
from pathlib import Path
from unittest import mock

import app


class DesktopWorkerTests(unittest.TestCase):
    def test_worker_reports_through_queue_without_tk_calls(self):
        desktop = app.SubtitleGeneratorApp.__new__(app.SubtitleGeneratorApp)
        desktop.ui_events = queue.Queue()
        desktop.whisper_model = object()
        desktop.loaded_model_name = "base"
        request = app.GenerationRequest(
            input_path="sample.wav",
            model_name="base",
            language_code=None,
            subtitle_style="karaoke",
            output_format="srt",
            output_base="sample_subtitle",
            overwrite=False,
            ffmpeg_path="ffmpeg.exe",
            initial_prompt="Aymal, OpenAI",
            carry_initial_prompt=True,
            corrections=(("open ai", "OpenAI"),),
        )

        with mock.patch.object(
            app,
            "transcribe_file",
            return_value={"text": "hello", "segments": []},
        ) as transcribe, mock.patch.object(
            app,
            "save_subtitles",
            return_value=[Path("sample_subtitle.srt"), Path("sample_subtitle_full.txt")],
        ) as save:
            desktop.process_audio(request)

        event_types = []
        while not desktop.ui_events.empty():
            event_types.append(desktop.ui_events.get_nowait()[0])

        self.assertEqual(
            event_types,
            ["progress", "progress", "progress", "success", "complete"],
        )
        self.assertNotIn("error", event_types)
        transcribe.assert_called_once_with(
            desktop.whisper_model,
            "sample.wav",
            None,
            ffmpeg_path="ffmpeg.exe",
            initial_prompt="Aymal, OpenAI",
            carry_initial_prompt=True,
        )
        save.assert_called_once_with(
            {"text": "hello", "segments": []},
            "sample_subtitle",
            "srt",
            "karaoke",
            overwrite=False,
            corrections=(("open ai", "OpenAI"),),
            strip_srt_punctuation=True,
        )


if __name__ == "__main__":
    unittest.main()
