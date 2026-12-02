import json
import tempfile
import unittest
from pathlib import Path

from modules.transcript_processor import process_transcript


class TranscriptProcessorTests(unittest.TestCase):
    def test_processes_vtt_and_preserves_timestamps(self):
        vtt = """WEBVTT

1
00:00:00.600 --> 00:00:05.898
Hello everyone.

2
00:00:05.898 --> 00:00:10.000
This is a prompt.

3
00:00:10.000 --> 00:00:12.000
This is a prompt.
"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "sample.vtt"
            source.write_text(vtt, encoding="utf-8")

            output = process_transcript(source, root / "cleaned")
            result = output["result"]

            self.assertEqual(3, result["statistics"]["source_cues"])
            self.assertEqual(2, result["statistics"]["cleaned_cues"])
            self.assertEqual(1, result["statistics"]["duplicate_cues_removed"])
            self.assertEqual("00:00:00.600", result["cues"][0]["start"])
            self.assertEqual("00:00:05.898", result["cues"][1]["start"])
            self.assertTrue(output["cleaned_text"].exists())
            self.assertTrue(output["json"].exists())

    def test_processes_srt_and_speaker_label(self):
        srt = """1
00:00:01,000 --> 00:00:03,500
<v Lois>Hello, everyone.</v>

2
00:00:04,000 --> 00:00:06,000
This is the next cue.
"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "sample.srt"
            source.write_text(srt, encoding="utf-8")

            output = process_transcript(source, root / "cleaned")
            cue = output["result"]["cues"][0]

            self.assertEqual("Lois", cue["speaker"])
            self.assertEqual("Hello, everyone.", cue["text"])
            self.assertEqual("00:00:01.000", cue["start"])

    def test_processes_plain_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "sample.txt"
            source.write_text("Lois: Hello.\n\nA prompt requires three things:\n\nSecond paragraph.", encoding="utf-8")

            output = process_transcript(source, root / "cleaned")
            result = json.loads(output["json"].read_text(encoding="utf-8"))

            self.assertEqual("Lois", result["paragraphs"][0]["speaker"])
            self.assertEqual("Hello.", result["paragraphs"][0]["text"])
            self.assertIsNone(result["paragraphs"][1]["speaker"])
            self.assertEqual("A prompt requires three things:", result["paragraphs"][1]["text"])
            self.assertEqual(3, len(result["paragraphs"]))


if __name__ == "__main__":
    unittest.main()
