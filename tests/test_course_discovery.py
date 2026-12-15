import json
import tempfile
import unittest
import urllib.error
import urllib.parse
from pathlib import Path
from unittest.mock import patch

from modules.course_discovery import (
    course_output_path, discover_course, discover_from_html, fetch_vimeo_title, main, vimeo_id,
)


COURSE_URL = "https://academy.openai.com/public/clubs/work-users-ynjqu/resources/chatgpt-basics"
OTHER_URL = "https://academy.openai.com/public/clubs/other/resources/chatgpt-basics"


def page(nodes, **overrides):
    resource = {
        "title": "Example course",
        "accessPolicy": "webAccess",
        "gatePolicy": None,
        "editorMode": "plate",
        "content": json.dumps(nodes),
    }
    resource.update(overrides)
    data = {"props": {"pageProps": {"resource": resource}}}
    return '<script id="__NEXT_DATA__" type="application/json">{0}</script>'.format(json.dumps(data))


class CourseDiscoveryTests(unittest.TestCase):
    def test_preserves_embed_order_and_parent(self):
        result = discover_from_html(page([
            {"type": "media_embed", "url": "https://player.vimeo.com/video/123?h=abc",
             "title": "First", "children": [{"text": ""}]},
            {"type": "a", "url": "https://vimeo.com/999", "children": [{"text": "Link"}]},
            {"type": "iframe", "src": "https://vimeo.com/456", "title": "Second"},
        ]), COURSE_URL)
        self.assertEqual("videos_found", result["status"])
        self.assertEqual(["123", "456"], [video["id"] for video in result["videos"]])
        self.assertEqual(["First", "Second"], [video["title"] for video in result["videos"]])
        self.assertEqual("https://player.vimeo.com/video/123?h=abc", result["videos"][0]["url"])
        self.assertEqual({"title": "Example course", "url": COURSE_URL}, result["videos"][1]["parent_course"])

    def test_public_resource_without_embeds(self):
        result = discover_from_html(page([{"type": "p", "children": [{"text": "Text"}]}]), COURSE_URL)
        self.assertEqual("no_vimeo_embeds_found", result["status"])
        self.assertEqual([], result["videos"])

    def test_access_and_missing_data_fail_explicitly(self):
        with self.assertRaisesRegex(RuntimeError, "not publicly accessible"):
            discover_from_html(page([], accessPolicy="membersOnly"), COURSE_URL)
        with self.assertRaisesRegex(RuntimeError, "public resource data"):
            discover_from_html("<html>Sign in</html>", COURSE_URL)

    def test_untitled_embed_uses_public_vimeo_metadata(self):
        url = "https://vimeo.com/123?share=copy"
        with patch("modules.course_discovery.fetch_vimeo_title", return_value="Video title") as fetch:
            result = discover_from_html(page([{
                "type": "media_embed", "url": url, "children": [{"text": ""}]
            }]), COURSE_URL)
        fetch.assert_called_once_with(url, "123")
        self.assertEqual("Video title", result["videos"][0]["title"])
        self.assertEqual(url, result["videos"][0]["url"])

    def test_vimeo_metadata_title_and_errors(self):
        class Response:
            def __init__(self, value):
                self.value = value

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def read(self):
                return json.dumps(self.value).encode("utf-8")

        url = "https://vimeo.com/123?share=copy"
        with patch("modules.course_discovery.urllib.request.urlopen",
                   return_value=Response({"video_id": 123, "title": " My video "})) as fetch:
            self.assertEqual("My video", fetch_vimeo_title(url, "123"))
            request_url = urllib.parse.urlsplit(fetch.call_args.args[0].full_url)
            self.assertEqual("vimeo.com", request_url.hostname)
            self.assertEqual([url], urllib.parse.parse_qs(request_url.query)["url"])
        with patch("modules.course_discovery.urllib.request.urlopen",
                   return_value=Response({"video_id": 456, "title": "Wrong video"})):
            with self.assertRaisesRegex(RuntimeError, "does not match"):
                fetch_vimeo_title(url, "123")
        with patch("modules.course_discovery.urllib.request.urlopen",
                   side_effect=urllib.error.HTTPError(url, 403, "Forbidden", {}, None)):
            with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
                discover_from_html(page([{"type": "video", "url": url}]), COURSE_URL)

    def test_unknown_vimeo_node_fails(self):
        with self.assertRaisesRegex(RuntimeError, "Unsupported Vimeo"):
            discover_from_html(page([{"type": "unknown", "url": "https://vimeo.com/123"}]), COURSE_URL)
        with self.assertRaisesRegex(RuntimeError, "Unsupported Vimeo embed URL"):
            discover_from_html(page([{"type": "video", "url": "https://vimeo.com/channels/123"}]), COURSE_URL)

    def test_only_accepts_vimeo_hosts_and_video_paths(self):
        self.assertIsNone(vimeo_id("https://vimeo.com.evil.example/123"))
        self.assertIsNone(vimeo_id("https://vimeo.com/channels/123"))
        self.assertEqual("123", vimeo_id("https://vimeo.com/123/abc"))

    def test_discover_course_fetches_and_records_supplied_url(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def read(self):
                return page([]).encode("utf-8")

        with patch("modules.course_discovery.urllib.request.urlopen", return_value=Response()) as urlopen:
            result = discover_course(OTHER_URL)
        self.assertEqual(OTHER_URL, urlopen.call_args.args[0].full_url)
        self.assertEqual(OTHER_URL, result["course"]["url"])

    def test_new_course_then_skip_and_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            courses = Path(directory)
            result = {"course": {"title": "Example", "url": COURSE_URL},
                      "status": "no_vimeo_embeds_found", "videos": []}
            with patch("modules.course_discovery.COURSES_DIR", courses), \
                    patch("sys.argv", ["course_discovery", COURSE_URL]), \
                    patch("modules.course_discovery.discover_course", return_value=result) as fetch, \
                    patch("builtins.input") as prompt:
                self.assertEqual(0, main())
                output = courses / "chatgpt-basics.json"
                self.assertEqual(result, json.loads(output.read_text(encoding="utf-8")))
                fetch.assert_called_once_with(COURSE_URL)
                prompt.assert_not_called()

                fetch.reset_mock()
                prompt.return_value = "n"
                self.assertEqual(0, main())
                fetch.assert_not_called()
                self.assertEqual(result, json.loads(output.read_text(encoding="utf-8")))

                prompt.side_effect = ["invalid", "yes"]
                updated = dict(result, status="videos_found")
                fetch.return_value = updated
                self.assertEqual(0, main())
                fetch.assert_called_once_with(COURSE_URL)
                self.assertEqual(updated, json.loads(output.read_text(encoding="utf-8")))

    def test_same_slug_different_course_and_existing_hashed_file(self):
        with tempfile.TemporaryDirectory() as directory:
            courses = Path(directory)
            first = courses / "chatgpt-basics.json"
            first.write_text(json.dumps({"course": {"url": COURSE_URL}}), encoding="utf-8")
            with patch("modules.course_discovery.COURSES_DIR", courses):
                second = course_output_path(OTHER_URL)
                self.assertNotEqual(first, second)
                second.write_text(json.dumps({"course": {"url": OTHER_URL}}), encoding="utf-8")
                first.unlink()
                self.assertEqual(second, course_output_path(OTHER_URL + "/?utm_source=test"))

    def test_overwrite_failure_and_no_input_preserve_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "existing.json"
            original = json.dumps({"course": {"url": COURSE_URL}})
            output.write_text(original, encoding="utf-8")
            with patch("modules.course_discovery.COURSES_DIR", Path(directory)), \
                    patch("sys.argv", ["course_discovery", COURSE_URL]), \
                    patch("modules.course_discovery.discover_course", side_effect=RuntimeError("failed")) as fetch, \
                    patch("builtins.input", return_value="y"):
                self.assertEqual(1, main())
                fetch.assert_called_once()
                self.assertEqual(original, output.read_text(encoding="utf-8"))
            with patch("modules.course_discovery.COURSES_DIR", Path(directory)), \
                    patch("sys.argv", ["course_discovery", COURSE_URL]), \
                    patch("modules.course_discovery.discover_course") as fetch, \
                    patch("builtins.input", side_effect=EOFError):
                self.assertEqual(1, main())
                fetch.assert_not_called()
                self.assertEqual(original, output.read_text(encoding="utf-8"))

    def test_custom_output_and_invalid_url(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "custom.json"
            output.write_text("unchanged", encoding="utf-8")
            with patch("sys.argv", ["course_discovery", COURSE_URL, "--output", str(output)]), \
                    patch("builtins.input", return_value=""), \
                    patch("modules.course_discovery.discover_course") as fetch:
                self.assertEqual(0, main())
                fetch.assert_not_called()
                self.assertEqual("unchanged", output.read_text(encoding="utf-8"))
            with patch("sys.argv", ["course_discovery", "https://example.com/course"]), \
                    patch("modules.course_discovery.discover_course") as fetch:
                self.assertEqual(1, main())
                fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
