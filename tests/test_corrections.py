import copy
import unittest

import subtitle_core as core


def segment(tokens, start=0.0):
    words = [{"word": text, "start": start + index * 0.2,
              "end": start + (index + 1) * 0.2}
             for index, text in enumerate(tokens)]
    return {"start": start, "end": start + len(tokens) * 0.2,
            "text": "".join(tokens), "words": words}


class CorrectionRegressionTests(unittest.TestCase):
    def test_keep_punctuation_preserves_phrase_edge_punctuation(self):
        segments = [segment([" Open", " AI,", " works!"])]
        rules = (("open ai", "OpenAI"),)
        srt = core.generate_srt_subtitles(segments, "standard", rules, strip_punctuation=False)
        self.assertIn("OpenAI, works!", srt)
        self.assertIn("OpenAI, works!", core.generate_plain_text_subtitles(segments, "standard", rules))
        words = core.apply_corrections_to_segments(segments, rules)[0]["words"]
        self.assertEqual(words[0]["word"], " OpenAI,")
        self.assertEqual(words[0]["start"], 0.0)
        self.assertEqual(words[0]["end"], 0.4)

    def test_phrase_can_cross_nearby_whisper_segments(self):
        segments = [segment([" open"]), segment([" ai", " works!"], 0.2)]
        result = core.apply_corrections_to_segments(segments, (("open ai", "OpenAI"),))
        self.assertEqual([item["text"] for item in result], ["OpenAI", "works!"])
        self.assertEqual(result[0]["words"][0]["end"], 0.4)
        self.assertEqual(result[1]["words"][0]["start"], 0.4)

    def test_entirely_consumed_later_segment_does_not_reappear(self):
        segments = [segment([" open"]), segment([" ai"], 0.2)]
        result = core.apply_corrections_to_segments(segments, (("open ai", "OpenAI"),))
        self.assertEqual(result[1]["text"], "")
        self.assertEqual(result[1]["words"], [])
        self.assertEqual(len(core.create_word_segments(result)), 1)

    def test_long_gap_prevents_phrase_matching(self):
        segments = [segment([" open"]), segment([" ai"], 10.0)]
        result = core.apply_corrections_to_segments(segments, (("open ai", "OpenAI"),))
        self.assertEqual([item["text"] for item in result], ["open", "ai"])

    def test_untimed_fallback_segment_prevents_cross_segment_matching(self):
        segments = [segment([" open"]), {"start": 0.2, "end": 0.3, "text": "pause"}, segment([" ai"], 0.3)]
        result = core.apply_corrections_to_segments(segments, (("open ai", "OpenAI"),))
        self.assertEqual([item["text"] for item in result], ["open", "pause", "ai"])

    def test_source_punctuation_is_literal(self):
        result = core.apply_corrections_to_segments(
            [segment([" NET", " .NET", " open,", " ai"])],
            ((".NET", "dotnet"), ("open ai", "OpenAI")),
        )
        self.assertEqual(result[0]["text"], "NET dotnet open, ai")

    def test_longest_match_and_non_cascading(self):
        rules = (("go high", "short"), ("go high level", "GoHighLevel"), ("GoHighLevel", "wrong"))
        result = core.apply_corrections_to_segments([segment([" go", " high", " level"])], rules)
        self.assertEqual(result[0]["text"], "GoHighLevel")

    def test_multiple_matches_inside_one_timed_word_emit_it_once(self):
        result = core.apply_corrections_to_segments(
            [segment([" OpenAI/Twilio"])], (("OpenAI", "Open AI"), ("Twilio", "TW")),
        )
        self.assertEqual(result[0]["text"], "Open AI/TW")
        self.assertEqual(len(result[0]["words"]), 1)

    def test_bare_english_word_tokens_can_still_match(self):
        result = core.apply_corrections_to_segments([segment(["open", "ai"])], (("open ai", "OpenAI"),))
        self.assertEqual(result[0]["text"], "OpenAI")

    def test_cjk_word_boundaries_and_input_are_preserved(self):
        segments = [segment(["你好", "世界"])]
        before = copy.deepcopy(segments)
        result = core.apply_corrections_to_segments(segments, (("unrelated", "unused"),))
        self.assertEqual(result[0]["text"], "你好世界")
        result[0]["words"][0]["word"] = "changed"
        self.assertEqual(segments, before)

    def test_matching_does_not_mutate_input(self):
        segments = [segment([" open"]), segment([" ai"], 0.2)]
        before = copy.deepcopy(segments)
        core.apply_corrections_to_segments(segments, (("open ai", "OpenAI"),))
        self.assertEqual(segments, before)

    def test_full_transcript_respects_the_same_pause_barrier(self):
        result = {"text": " open ai", "segments": [segment([" open"]), segment([" ai"], 10.0)]}
        self.assertEqual(core._correct_full_transcript(result, (("open ai", "OpenAI"),)), "open ai")

    def test_full_transcript_preserves_words_missing_from_timing_data(self):
        result = {"text": "we use open ai", "segments": [segment([" open", " ai"])]}
        self.assertEqual(core._correct_full_transcript(result, (("open ai", "OpenAI"),)), "we use OpenAI")

    def test_full_transcript_keeps_correction_punctuation_across_segments(self):
        result = {"text": " open ai, works!", "segments": [segment([" open"]), segment([" ai,", " works!"], 0.2)]}
        self.assertEqual(core._correct_full_transcript(result, (("open ai", "OpenAI"),)), "OpenAI, works!")

    def test_unrelated_correction_preserves_space_before_technical_punctuation(self):
        result = {"text": " We use .NET.", "segments": [segment([" We", " use"]), segment([" .NET."], 0.4)]}
        self.assertEqual(core._correct_full_transcript(result, (("unrelated", "unused"),)), "We use .NET.")


if __name__ == "__main__":
    unittest.main()
