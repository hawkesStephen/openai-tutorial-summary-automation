import json
import os
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from modules.summarizer import call_openai, load_dotenv, render_markdown, summarize_transcript, validate_summary


SAMPLE_SUMMARY = {
    "executive_summary": "An introduction to prompt engineering.",
    "detailed_summary": [
        {"topic": "Prompts", "explanation": "A prompt is an instruction or question.", "timestamps": ["00:00:00.600"]}
    ],
    "key_learning_points": ["Use context, role, and expectation."],
    "practical_applications": ["Improve workplace prompts."],
    "important_terminology": [
        {"term": "Prompt", "definition": "A question or instruction.", "timestamps": ["00:00:13.320"]}
    ],
    "prompts_and_examples": {
        "actual_prompts": [
            {
                "prompt": "Can you help me understand the current trends in global markets?",
                "timestamps": ["00:01:37.340"],
                "context": "Initial global markets example.",
            }
        ],
        "actual_examples": ["The global market trends example."],
        "suggested_prompts": [],
    },
    "timestamped_outline": [
        {"section": "Introduction", "start": "00:00:00.600", "summary": "The speaker introduces prompt engineering."}
    ],
}


class SummarizerTests(unittest.TestCase):
    def test_load_dotenv_without_overwriting_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            env_path = Path(directory) / ".env"
            env_path.write_text(
                "# test configuration\n"
                "OPENAI_TEST_KEY=\"test-secret\"\n"
                "OPENAI_EXISTING_KEY=from-file\n",
                encoding="utf-8",
            )
            os.environ.pop("OPENAI_TEST_KEY", None)
            os.environ["OPENAI_EXISTING_KEY"] = "from-environment"

            load_dotenv(env_path)

            self.assertEqual("test-secret", os.environ["OPENAI_TEST_KEY"])
            self.assertEqual("from-environment", os.environ["OPENAI_EXISTING_KEY"])
            os.environ.pop("OPENAI_TEST_KEY", None)
            os.environ.pop("OPENAI_EXISTING_KEY", None)

    def test_summarizes_with_transport_and_caches_result(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "1030188354.json"
            source.write_text(
                json.dumps({
                    "paragraphs": [
                        {"start": "00:00:00.600", "text": "A prompt is an instruction."}
                    ]
                }),
                encoding="utf-8",
            )
            calls = []

            def transport(prompt, model):
                calls.append((prompt, model))
                return SAMPLE_SUMMARY

            first = summarize_transcript(
                source,
                root / "summaries",
                video_title="Introduction to Prompt Engineering",
                transport=transport,
            )
            second = summarize_transcript(
                source,
                root / "summaries",
                video_title="Introduction to Prompt Engineering",
                transport=transport,
            )

            self.assertEqual(1, len(calls))
            self.assertTrue(first["json"].exists())
            self.assertTrue(first["markdown"].exists())
            self.assertTrue(second["cache"].exists())
            self.assertIn("Executive summary", first["markdown"].read_text(encoding="utf-8"))

    def test_validation_requires_module_fields(self):
        incomplete = dict(SAMPLE_SUMMARY)
        incomplete.pop("timestamped_outline")
        with self.assertRaisesRegex(RuntimeError, "timestamped_outline"):
            validate_summary(incomplete)

    def test_validation_rejects_malformed_nested_fields(self):
        summary = deepcopy(SAMPLE_SUMMARY)
        del summary["prompts_and_examples"]["actual_prompts"][0]["context"]
        with self.assertRaisesRegex(RuntimeError, "actual_prompts\\[0\\].context"):
            validate_summary(summary)
        summary = deepcopy(SAMPLE_SUMMARY)
        summary["executive_summary"] = None
        with self.assertRaisesRegex(RuntimeError, "executive_summary"):
            validate_summary(summary)

    def test_markdown_empty_messages_only_appear_for_empty_lists(self):
        summary = deepcopy(SAMPLE_SUMMARY)
        summary["prompts_and_examples"]["suggested_prompts"] = ["Try this."]
        markdown = render_markdown(summary)
        self.assertIn("The global market trends example.", markdown)
        self.assertNotIn("None identified.", markdown)
        self.assertIn("Try this.", markdown)
        self.assertNotIn("None suggested.", markdown)

    def test_incomplete_response_is_not_accepted(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def read(self):
                return json.dumps({
                    "status": "incomplete",
                    "output_text": json.dumps(SAMPLE_SUMMARY),
                }).encode("utf-8")

        with patch("modules.summarizer.urllib.request.urlopen", return_value=Response()):
            with self.assertRaisesRegex(RuntimeError, "incomplete"):
                call_openai("prompt", api_key="test-key")

    def test_extracts_responses_api_message_content(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def read(self):
                return json.dumps({
                    "status": "completed",
                    "output": [{
                        "type": "message",
                        "content": [{"type": "output_text", "text": json.dumps(SAMPLE_SUMMARY)}],
                    }],
                }).encode("utf-8")

        with patch("modules.summarizer.urllib.request.urlopen", return_value=Response()):
            self.assertEqual(SAMPLE_SUMMARY, call_openai("prompt", api_key="test-key"))


if __name__ == "__main__":
    unittest.main()
