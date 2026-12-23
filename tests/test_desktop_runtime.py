import io
import queue
import sys
import tkinter as tk
import types
import unittest
from pathlib import Path
from unittest import mock

import app


class DesktopRuntimeTests(unittest.TestCase):
    def test_existing_console_streams_are_preserved(self):
        with mock.patch("builtins.open") as open_sink:
            before = sys.stdout, sys.stderr
            app.ensure_desktop_standard_streams()
            self.assertEqual((sys.stdout, sys.stderr), before)
            open_sink.assert_not_called()

    def test_missing_streams_share_a_sink_that_is_not_reopened(self):
        sink = io.StringIO()
        with mock.patch.object(sys, "stdout", None), mock.patch.object(sys, "stderr", None):
            with mock.patch("builtins.open", return_value=sink) as open_sink:
                app.ensure_desktop_standard_streams()
                self.assertIs(sys.stdout, sink)
                self.assertIs(sys.stderr, sink)
                sys.stderr.write("progress")
                app.ensure_desktop_standard_streams()
                open_sink.assert_called_once()
        self.assertEqual(sink.getvalue(), "progress")

    def test_only_missing_stream_is_replaced(self):
        for missing_name, real_name in (("stdout", "stderr"), ("stderr", "stdout")):
            with self.subTest(stream=missing_name):
                real_stream, sink = io.StringIO(), io.StringIO()
                with mock.patch.object(sys, missing_name, None), mock.patch.object(sys, real_name, real_stream):
                    with mock.patch("builtins.open", return_value=sink):
                        app.ensure_desktop_standard_streams()
                        self.assertIs(getattr(sys, missing_name), sink)
                        self.assertIs(getattr(sys, real_name), real_stream)

    def test_sink_open_failure_does_not_partially_replace_streams(self):
        with mock.patch.object(sys, "stdout", None), mock.patch.object(sys, "stderr", None):
            with mock.patch("builtins.open", side_effect=OSError("cannot open sink")):
                with self.assertRaises(OSError):
                    app.ensure_desktop_standard_streams()
                self.assertIsNone(sys.stdout)
                self.assertIsNone(sys.stderr)

    def test_gui_startup_initializes_streams_before_creating_the_window(self):
        sink = io.StringIO()
        def create_window():
            self.assertIs(sys.stderr, sink)
            raise RuntimeError("simulated startup failure")
        drag_drop = types.SimpleNamespace(TkinterDnD=types.SimpleNamespace(Tk=create_window))
        with mock.patch.object(sys, "stdout", None), mock.patch.object(sys, "stderr", None):
            with mock.patch("builtins.open", return_value=sink), mock.patch.dict(sys.modules, {"tkinterdnd2": drag_drop}):
                with self.assertRaisesRegex(RuntimeError, "startup failure"):
                    app.main()
                self.assertIs(sys.stderr, sink)
                self.assertFalse(sink.closed)

    def test_icon_is_found_in_source_and_unpacked_executable(self):
        self.assertTrue(app.app_icon_path().is_file())
        with mock.patch.object(sys, "_MEIPASS", "bundle", create=True):
            self.assertEqual(app.app_icon_path(), Path("bundle", "assets", "app.ico"))

    def test_icon_failure_does_not_stop_startup(self):
        root = mock.Mock()
        root.iconbitmap.side_effect = tk.TclError("unsupported icon")
        app.apply_window_icon(root)
        root.iconbitmap.assert_called_once_with(default=str(app.app_icon_path()))

    def test_window_keeps_its_size_and_is_centered_when_there_is_room(self):
        self.assertEqual(app.fit_window(700, 780, (0, 0, 1920, 1040), (16, 40)),
                         (780, 602, 110))

    def test_window_height_is_limited_to_the_work_area(self):
        for work_height, expected in ((820, 780), (819, 779), (720, 680), (590, 550)):
            with self.subTest(work_height=work_height):
                height, _x, y = app.fit_window(700, 780, (0, 0, 1366, work_height), (16, 40))
                self.assertEqual(height, expected)
                self.assertEqual(y, 0)

    def test_window_stays_inside_an_offset_work_area(self):
        area = (-1366, 40, 0, 768)
        for center in ((-1366, 40), (0, 768), (5000, -5000)):
            with self.subTest(center=center):
                height, x, y = app.fit_window(620, 560, area, (16, 40), center)
                self.assertEqual(height, 560)
                self.assertGreaterEqual(x, area[0])
                self.assertGreaterEqual(y, area[1])
                self.assertLessEqual(x + 620 + 16, area[2])
                self.assertLessEqual(y + height + 40, area[3])

    def test_window_wider_than_the_screen_keeps_its_left_edge_visible(self):
        self.assertEqual(app.fit_window(700, 780, (0, 0, 640, 480), (16, 40)), (440, 0, 0))

    def test_worker_failure_keeps_windowed_streams_and_reports_completion(self):
        desktop = app.SubtitleGeneratorApp.__new__(app.SubtitleGeneratorApp)
        desktop.ui_events = queue.Queue()
        desktop.whisper_model = object()
        desktop.loaded_model_name = "base"
        request = app.GenerationRequest("sample.wav", "base", "en", "karaoke", "srt",
                                        "sample_subtitle", False, "ffmpeg.exe")
        sink = io.StringIO()
        with mock.patch.object(sys, "stdout", None), mock.patch.object(sys, "stderr", None):
            with mock.patch("builtins.open", return_value=sink), mock.patch.object(app, "transcribe_file", side_effect=RuntimeError("decode failed")):
                app.ensure_desktop_standard_streams()
                desktop.process_audio(request)
                self.assertIs(sys.stderr, sink)
                self.assertFalse(sink.closed)
        events = []
        while not desktop.ui_events.empty():
            events.append(desktop.ui_events.get_nowait())
        self.assertIn(("error", "Error during transcription: decode failed"), events)
        self.assertEqual(events[-1], ("complete", None))


if __name__ == "__main__":
    unittest.main()
