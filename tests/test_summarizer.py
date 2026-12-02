import json
import os
import tempfile
import unittest
from pathlib import Path

from modules.summarizer import load_dotenv, summarize_transcript, validate_summary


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


if __name__ == "__main__":
    unittest.main()
