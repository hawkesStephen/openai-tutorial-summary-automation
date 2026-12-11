import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main
from test_course_synthesis import SYNTHESIS
from test_summarizer import SAMPLE_SUMMARY


ROOT = Path(__file__).resolve().parent.parent
VTT = b"WEBVTT\n\n00:00:00.600 --> 00:00:02.000\nA prompt is an instruction.\n"
TRACK = {"id": 1, "lang": "en", "label": "English", "kind": "subtitles",
         "url": "https://captions.vimeo.com/example"}


class MainTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        old_cwd = Path.cwd()
        os.chdir(self.temp.name)
        self.addCleanup(os.chdir, old_cwd)
        self.root = Path(self.temp.name)

    def write_course(self, name, course):
        path = self.root / "courses" / (name + ".json")
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(course), encoding="utf-8")
        return path

    def test_run_uses_recorded_no_embed_course_without_network(self):
        source = json.loads((ROOT / "courses" / "chatgpt-basics.json").read_text(encoding="utf-8"))
        self.write_course("chatgpt-basics", source)
        stdout = io.StringIO()
        with patch("urllib.request.urlopen", side_effect=AssertionError("unexpected network")), \
                contextlib.redirect_stdout(stdout):
            self.assertEqual(0, main.main(["run", source["course"]["url"]]))
        self.assertIn("No Vimeo videos found", stdout.getvalue())
        self.assertFalse((self.root / "summaries").exists())

    def test_run_end_to_end_and_reuses_all_work(self):
        course = {
            "course": {"title": "Course", "url": "https://academy.openai.com/resources/course"},
            "status": "videos_found",
            "videos": [{"id": "123", "title": "First"}, {"id": "456", "title": "Second"}],
        }
        self.write_course("course", course)

        def openai(prompt, **kwargs):
            return SYNTHESIS if kwargs.get("schema_name") == "course_synthesis" else SAMPLE_SUMMARY

        with patch("main.get_tracks", return_value=[TRACK]) as tracks, \
                patch("main.fetch", return_value=(VTT, {"Content-Type": "text/vtt"})) as fetch, \
                patch("modules.summarizer.call_openai", side_effect=openai) as video_api, \
                patch("modules.course_synthesis.call_openai", side_effect=openai) as course_api, \
                patch("modules.transcript_processor.process_transcript",
                      wraps=main.transcript_processor.process_transcript) as process:
            self.assertEqual(0, main.main(["run", course["course"]["url"]]))
            self.assertEqual(0, main.main(["run", course["course"]["url"]]))
            self.assertEqual(2, tracks.call_count)
            self.assertEqual(2, fetch.call_count)
            self.assertEqual(2, process.call_count)
            self.assertEqual(2, video_api.call_count)
            self.assertEqual(1, course_api.call_count)
        self.assertTrue((self.root / "transcripts" / "original" / "456.vtt").is_file())
        self.assertTrue((self.root / "summaries" / "courses" / "course.md").is_file())

    def test_working_with_files_record_synthesizes_existing_summary(self):
        record = json.loads((ROOT / "courses" / "working-with-files.json").read_text(encoding="utf-8"))
        course_path = self.write_course("working-with-files", record)
        summaries = self.root / "summaries" / "videos"
        summaries.mkdir(parents=True)
        (summaries / "1116807602.json").write_text(json.dumps(SAMPLE_SUMMARY), encoding="utf-8")
        result = dict(SYNTHESIS)
        result.update(learning_objectives=[], shared_concepts=[], combined_learning_points=[],
                      practical_applications=[], important_terminology=[], recommended_next_steps=[],
                      connections_and_overlaps=[])
        with patch("modules.course_synthesis.call_openai", return_value=result):
            self.assertEqual(0, main.main(["synthesize", str(course_path)]))
        output = json.loads((self.root / "summaries" / "courses" / "working-with-files.json")
                            .read_text(encoding="utf-8"))
        self.assertEqual("Uploading a File to ChatGPT", output["videos"][0]["title"])

    def test_missing_transcript_fails_without_summarizing(self):
        course = {"course": {"title": "Course", "url": "https://academy.openai.com/resources/course"},
                  "status": "videos_found", "videos": [{"id": "123", "title": "First"}]}
        self.write_course("course", course)
        stderr = io.StringIO()
        with patch("main.get_tracks", return_value=[]), \
                patch("modules.summarizer.call_openai") as api, contextlib.redirect_stderr(stderr):
            self.assertEqual(1, main.main(["run", course["course"]["url"]]))
        self.assertIn("Video 123", stderr.getvalue())
        self.assertIn("No public text tracks", stderr.getvalue())
        api.assert_not_called()

    def test_retrieve_rejects_bad_transcript_and_ids(self):
        with patch("main.get_tracks", return_value=[TRACK]), \
                patch("main.fetch", return_value=(b"<html>not captions</html>", {})):
            self.assertEqual(1, main.main(["retrieve", "--video-id", "123"]))
        self.assertFalse((self.root / "transcripts" / "original" / "123.vtt").exists())
        with patch("main.get_tracks") as tracks:
            self.assertEqual(1, main.main(["retrieve", "--video-id", "../123"]))
            tracks.assert_not_called()

    def test_changed_original_transcript_reprocesses(self):
        original = self.root / "123.vtt"
        cleaned = self.root / "cleaned"
        original.write_bytes(VTT)
        with patch("modules.transcript_processor.process_transcript",
                   wraps=main.transcript_processor.process_transcript) as process:
            main.process_cached(original, cleaned)
            main.process_cached(original, cleaned)
            original.write_bytes(VTT.replace(b"instruction", b"question"))
            main.process_cached(original, cleaned)
        self.assertEqual(2, process.call_count)
        self.assertIn("question", (cleaned / "123.txt").read_text(encoding="utf-8"))

    def test_individual_commands_and_new_discovery(self):
        course = {"course": {"title": "Course", "url": "https://academy.openai.com/resources/course"},
                  "status": "videos_found", "videos": [{"id": "123", "title": "First"}]}
        with patch("main.course_discovery.discover_course", return_value=course) as discover:
            self.assertEqual(0, main.main(["discover", course["course"]["url"]]))
            discover.assert_called_once_with(course["course"]["url"])
        with patch("main.get_tracks", return_value=[TRACK]), \
                patch("main.fetch", return_value=(VTT, {"Content-Type": "text/vtt"})):
            self.assertEqual(0, main.main(["retrieve", "--video-id", "123"]))
        self.assertEqual(0, main.main(["process", str(Path("transcripts") / "original" / "123.vtt")]))
        with patch("modules.summarizer.call_openai", return_value=SAMPLE_SUMMARY) as api:
            self.assertEqual(0, main.main(["summarize", str(Path("transcripts") / "cleaned" / "123.json"),
                                           "--video-title", "First"]))
            api.assert_called_once()
        self.assertTrue((self.root / "summaries" / "videos" / "123.md").is_file())

    def test_invalid_cached_transcript_and_course_fail_before_api(self):
        with patch("main.get_tracks", return_value=[TRACK]), \
                patch("main.fetch", return_value=(VTT, {})):
            self.assertEqual(0, main.main(["retrieve", "--video-id", "123"]))
        path = self.root / "transcripts" / "original" / "123.vtt"
        path.write_bytes(VTT.replace(b"instruction", b"fabrication"))
        with patch("main.get_tracks") as tracks, patch("builtins.input", return_value="n") as prompt:
            self.assertEqual(1, main.main(["retrieve", "--video-id", "123"]))
            tracks.assert_not_called()
            prompt.assert_called_once()
        course = {"course": {"title": "Course", "url": "https://academy.openai.com/resources/course"},
                  "status": "videos_found", "videos": [{"id": "123", "title": "First"},
                                                       {"id": "../456", "title": "Bad"}]}
        self.write_course("course", course)
        with patch("main.retrieve_transcript") as retrieve, \
                patch("modules.summarizer.call_openai") as api:
            self.assertEqual(1, main.main(["run", course["course"]["url"]]))
            retrieve.assert_not_called()
            api.assert_not_called()

    def test_run_refreshes_invalid_cache_after_confirmation(self):
        course = {"course": {"title": "Course", "url": "https://academy.openai.com/resources/course"},
                  "status": "videos_found", "videos": [{"id": "123", "title": "First"}]}
        self.write_course("course", course)
        original_dir = self.root / "transcripts" / "original"
        original_dir.mkdir(parents=True)
        transcript = original_dir / "123.vtt"
        metadata = original_dir / "123.json"
        transcript.write_bytes(VTT.replace(b"\n", b"\r\n"))
        metadata.write_text(json.dumps({"video_id": "123", "bytes": len(VTT)}), encoding="utf-8")
        synthesis = dict(SYNTHESIS)
        synthesis.update(learning_objectives=[], shared_concepts=[], combined_learning_points=[],
                         practical_applications=[], important_terminology=[], recommended_next_steps=[],
                         connections_and_overlaps=[])
        stderr = io.StringIO()
        with patch("builtins.input", return_value="yes") as prompt, \
                patch("main.get_tracks", return_value=[TRACK]) as tracks, \
                patch("main.fetch", return_value=(VTT, {})), \
                patch("modules.summarizer.call_openai", return_value=SAMPLE_SUMMARY), \
                patch("modules.course_synthesis.call_openai", return_value=synthesis), \
                contextlib.redirect_stderr(stderr):
            self.assertEqual(0, main.main(["run", course["course"]["url"]]))
        prompt.assert_called_once()
        tracks.assert_called_once_with("123")
        self.assertIn("cache check failed", stderr.getvalue())
        self.assertIn("overwrite the transcript and metadata", stderr.getvalue())
        self.assertEqual(VTT, transcript.read_bytes())
        self.assertEqual(len(VTT), json.loads(metadata.read_text(encoding="utf-8"))["bytes"])
        self.assertTrue((self.root / "summaries" / "courses" / "course.json").exists())

    def test_declined_or_unavailable_confirmation_preserves_cache(self):
        original_dir = self.root / "transcripts" / "original"
        original_dir.mkdir(parents=True)
        transcript = original_dir / "123.vtt"
        metadata = original_dir / "123.json"
        transcript.write_bytes(VTT)
        metadata.write_text("{invalid json", encoding="utf-8")
        for answer in ("", EOFError()):
            with self.subTest(answer=answer), \
                    patch("builtins.input", side_effect=answer if isinstance(answer, Exception) else None,
                          return_value=answer if isinstance(answer, str) else None), \
                    patch("main.get_tracks") as tracks:
                self.assertEqual(1, main.main(["retrieve", "--video-id", "123"]))
                tracks.assert_not_called()
                self.assertEqual(VTT, transcript.read_bytes())
                self.assertEqual("{invalid json", metadata.read_text(encoding="utf-8"))

    def test_incomplete_cache_prompts_and_failed_retrieval_preserves_existing_file(self):
        original_dir = self.root / "transcripts" / "original"
        original_dir.mkdir(parents=True)
        transcript = original_dir / "123.vtt"
        transcript.write_bytes(VTT)
        with patch("builtins.input", return_value="y") as prompt, \
                patch("main.get_tracks", return_value=[TRACK]), \
                patch("main.fetch", return_value=(b"invalid captions", {})):
            self.assertEqual(1, main.main(["retrieve", "--video-id", "123"]))
        prompt.assert_called_once()
        self.assertEqual(VTT, transcript.read_bytes())
        self.assertFalse((original_dir / "123.json").exists())


if __name__ == "__main__":
    unittest.main()
