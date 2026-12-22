import json
import tempfile
import types
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest import mock

import app
import main
import subtitle_core as core


def segment(tokens, start=0.0):
    words = [{"word": text, "start": start + index * 0.2, "end": start + (index + 1) * 0.2}
             for index, text in enumerate(tokens)]
    return {"start": start, "end": start + len(tokens) * 0.2,
            "text": "".join(tokens), "words": words}


class FlexibleMatchingTests(unittest.TestCase):
    RULES = core.parse_correction_rules("n is n => n8n\nn 8 n => n8n\nopen ai => OpenAI")

    def test_spelled_out_names_match_common_variants(self):
        for heard in ("N is N", "N, is N", "N,is,N", "N-is-N", "N - is - N", "N.8.N", "n  8  n"):
            with self.subTest(heard=heard):
                self.assertEqual(core.apply_corrections(f"use {heard}.", self.RULES), "use n8n.")

    def test_timed_words_match_common_variants(self):
        # Whisper emits "N-is-N" as separate words without leading spaces.
        for tokens in ([" N,", " is", " N."], [" N", "-is", "-N."], [" N", ".8", ".N."]):
            with self.subTest(tokens=tokens):
                result = core.apply_corrections_to_segments([segment(tokens)], self.RULES)
                self.assertEqual(result[0]["text"], "n8n.")
                self.assertEqual(result[0]["words"][0]["end"], 0.2 * 3)

    def test_ordinary_phrases_match_hyphens_but_not_clause_breaks(self):
        self.assertEqual(core.apply_corrections("open-AI", self.RULES), "OpenAI")
        for text in ("keep it open, AI helps", "keep it open. AI helps", "keep it open - AI helps"):
            with self.subTest(text=text):
                self.assertEqual(core.apply_corrections(text, self.RULES), text)

    def test_sentence_breaks_and_larger_words_do_not_match(self):
        for text in ("Press N. Is N next?", "Plan is new", "n is not"):
            with self.subTest(text=text):
                self.assertEqual(core.apply_corrections(text, self.RULES), text)


class SavedTerminologyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "new folder" / "terminology.json"

    def test_missing_file_gives_empty_settings(self):
        self.assertEqual(core.load_terminology(self.path), core.Terminology())

    def test_round_trip_retains_comments_and_unicode(self):
        saved = core.Terminology("Anthropic, n8n, أيمل", True, "# names\nentropic => Anthropic")
        core.save_terminology(saved, self.path)
        self.assertEqual(core.load_terminology(self.path), saved)
        core.save_terminology(core.Terminology(), self.path)
        self.assertEqual(core.load_terminology(self.path), core.Terminology())

    def test_invalid_files_are_rejected_without_being_changed(self):
        self.path.parent.mkdir()
        for content in ("{broken", "[]", json.dumps({"correction_rules": ["no separator"]}),
                        json.dumps({"vocabulary_hints": 5})):
            with self.subTest(content=content):
                self.path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    core.load_terminology(self.path)
                self.assertEqual(self.path.read_text(encoding="utf-8"), content)

    def test_windows_path_uses_the_user_profile(self):
        fake_os = types.SimpleNamespace(name="nt", environ={"APPDATA": "profile"})
        with mock.patch.object(core, "os", fake_os):
            self.assertEqual(core.get_terminology_path(),
                             Path("profile") / "AI Subtitle Generator" / "terminology.json")

    def make_desktop(self):
        desktop = app.SubtitleGeneratorApp.__new__(app.SubtitleGeneratorApp)
        desktop.root = mock.Mock()
        desktop.terminology_summary = mock.Mock()
        desktop.initial_prompt, desktop.correction_rules = None, ()
        return desktop

    def test_desktop_restores_saved_terminology(self):
        desktop = self.make_desktop()
        saved = core.Terminology("Anthropic", True, "# names\nentropic => Anthropic")
        with mock.patch.object(app, "load_terminology", return_value=saved):
            desktop._restore_terminology()
        self.assertEqual(desktop.initial_prompt, "Anthropic")
        self.assertTrue(desktop.carry_initial_prompt)
        self.assertEqual(desktop.correction_rules, (("entropic", "Anthropic"),))
        desktop.terminology_summary.set.assert_called_once_with("9-character hint, 1 correction(s)")

    def test_desktop_starts_when_saved_terminology_is_invalid(self):
        desktop = self.make_desktop()
        with mock.patch.object(app, "load_terminology", side_effect=ValueError("broken")):
            desktop._restore_terminology()
        self.assertEqual(desktop.correction_rules, ())
        desktop.root.after.assert_called_once()


class HintLengthTests(unittest.TestCase):
    def test_unavailable_tokenizer_is_not_an_error(self):
        with mock.patch.object(core, "_load_hint_encoding", return_value=None):
            self.assertIsNone(core.count_hint_tokens("Anthropic"))
            self.assertEqual(core.count_hint_tokens("  "), 0)

    def test_tokenizer_counts_hints_when_whisper_is_installed(self):
        if core._load_hint_encoding() is None:
            self.skipTest("Whisper tokenizer is not installed")
        self.assertGreater(core.count_hint_tokens("Anthropic, n8n"), 2)
        self.assertGreater(core.count_hint_tokens("Qdrant, " * 120), core.MAX_HINT_TOKENS)

    def test_cli_warns_only_when_hints_are_too_long(self):
        args = main.build_parser().parse_args(["sample.wav", "--prompt", "Anthropic"])
        for tokens, warned in ((core.MAX_HINT_TOKENS, False), (core.MAX_HINT_TOKENS + 1, True), (None, False)):
            with self.subTest(tokens=tokens), redirect_stderr(StringIO()) as errors:
                with mock.patch.object(main, "count_hint_tokens", return_value=tokens):
                    self.assertEqual(main.resolve_terminology(args), ("Anthropic", ()))
                self.assertEqual("WARNING" in errors.getvalue(), warned)


if __name__ == "__main__":
    unittest.main()
