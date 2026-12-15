import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from modules.course_synthesis import SYNTHESIS_SCHEMA, synthesize_course, validate_synthesis
from test_summarizer import SAMPLE_SUMMARY


POINT = {"text": "Use context.", "references": [
    {"video_id": "123", "timestamps": ["00:00:00.600"]}
]}
SYNTHESIS = {
    "description": "A course about prompts.",
    "learning_objectives": [POINT],
    "shared_concepts": [POINT],
    "combined_learning_points": [POINT],
    "practical_applications": [POINT],
    "important_terminology": [{"term": "Prompt", "definition": "An instruction.",
                               "references": POINT["references"]}],
    "recommended_next_steps": [POINT],
    "connections_and_overlaps": [POINT],
    "final_course_summary": "Use clear prompts.",
}


class CourseSynthesisTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.course_path = self.root / "example.json"
        self.summaries = self.root / "videos"
        self.summaries.mkdir()
        self.course = {
            "course": {"title": "Original course title", "description": "Original description",
                       "url": "https://academy.openai.com/example"},
            "status": "videos_found",
            "videos": [{"id": "123", "title": "First video"},
                       {"id": "456", "title": "Second video"}],
        }
        self.write_course()
        for video in self.course["videos"]:
            (self.summaries / (video["id"] + ".json")).write_text(
                json.dumps(SAMPLE_SUMMARY), encoding="utf-8")
        self.output = self.root / "courses"

    def write_course(self):
        self.course_path.write_text(json.dumps(self.course), encoding="utf-8")

    def synthesize(self, transport):
        return synthesize_course(self.course_path, self.summaries, self.output, transport=transport)

    def test_multiple_videos_outputs_and_repeated_cache(self):
        calls = []

        def transport(prompt, model):
            calls.append((prompt, model))
            return deepcopy(SYNTHESIS)

        first = self.synthesize(transport)
        first["markdown"].unlink()
        second = self.synthesize(transport)
        self.assertEqual(1, len(calls))
        self.assertEqual(first["cache"], second["cache"])
        self.assertTrue(first["cache"].is_file())
        result = json.loads(first["json"].read_text(encoding="utf-8"))
        self.assertEqual(self.course["course"], result["course"])
        self.assertEqual(["First video", "Second video"], [v["title"] for v in result["videos"]])
        self.assertEqual(SAMPLE_SUMMARY, result["videos"][0]["summary"])
        markdown = second["markdown"].read_text(encoding="utf-8")
        self.assertIn("# Original course title", markdown)
        self.assertIn("Second video", markdown)
        self.assertIn("### First video (123)", markdown)
        self.assertIn("#### Detailed summary", markdown)
        self.assertIn("00:00:00.600", markdown)
        self.assertIn("Connections and overlaps", markdown)
        self.assertIn("Original description", calls[0][0])
        self.assertNotIn("suggested_prompts", calls[0][0])

    def test_changed_inputs_invalidate_cache(self):
        calls = []

        def transport(prompt, model):
            calls.append(prompt)
            return deepcopy(SYNTHESIS)

        self.synthesize(transport)
        self.course["videos"][1]["title"] = "New title"
        self.write_course()
        self.synthesize(transport)
        self.assertEqual(2, len(calls))

    def test_missing_summary_and_no_videos_do_not_call_transport(self):
        (self.summaries / "456.json").unlink()
        with self.assertRaisesRegex(RuntimeError, "Missing summary for video 456"):
            self.synthesize(lambda *args: self.fail("unexpected API call"))
        self.course["videos"] = []
        self.course["status"] = "no_vimeo_embeds_found"
        self.write_course()
        with self.assertRaisesRegex(RuntimeError, "No Vimeo videos"):
            self.synthesize(lambda *args: self.fail("unexpected API call"))

    def test_strict_validation_rejects_missing_extra_and_wrong_types(self):
        for mutate, message in (
            (lambda x: x.pop("description"), "description"),
            (lambda x: x.update(extra="bad"), "extra"),
            (lambda x: x["learning_objectives"][0].update(extra="bad"), "extra"),
            (lambda x: x.update(learning_objectives="wrong"), "learning_objectives"),
            (lambda x: x["learning_objectives"][0]["references"][0].update(timestamps=[1]), "timestamps"),
        ):
            value = deepcopy(SYNTHESIS)
            mutate(value)
            with self.subTest(message=message), self.assertRaisesRegex(RuntimeError, message):
                validate_synthesis(value)

    def test_invalid_response_or_reference_is_not_cached(self):
        invalid = deepcopy(SYNTHESIS)
        invalid["learning_objectives"][0]["references"][0]["timestamps"] = ["99:00:00"]
        with self.assertRaisesRegex(RuntimeError, "Unknown timestamp"):
            self.synthesize(lambda *args: invalid)
        self.assertFalse(self.output.exists())
        with self.assertRaisesRegex(RuntimeError, "must be an object"):
            self.synthesize(lambda *args: [])
        self.assertFalse(self.output.exists())

    def test_openai_request_uses_strict_schema_and_rejects_invalid_json(self):
        class Response:
            def __init__(self, value):
                self.value = value

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def read(self):
                return json.dumps({"status": "completed", "output_text": self.value}).encode()

        with patch("modules.summarizer.urllib.request.urlopen",
                   return_value=Response(json.dumps(SYNTHESIS))) as urlopen:
            synthesize_course(self.course_path, self.summaries, self.output, api_key="test-key")
        body = json.loads(urlopen.call_args.args[0].data)
        fmt = body["text"]["format"]
        self.assertTrue(fmt["strict"])
        self.assertEqual(SYNTHESIS_SCHEMA, fmt["schema"])
        self.assertFalse(body["store"])
        with patch("modules.summarizer.urllib.request.urlopen", return_value=Response("not json")):
            with self.assertRaisesRegex(RuntimeError, "not valid JSON"):
                synthesize_course(self.course_path, self.summaries, self.root / "other", api_key="test-key")


if __name__ == "__main__":
    unittest.main()
