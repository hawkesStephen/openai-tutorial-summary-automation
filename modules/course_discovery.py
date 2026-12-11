import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path


COURSES_DIR = Path("courses")


class NextDataParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_data = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("id") == "__NEXT_DATA__":
            self.in_data = True

    def handle_data(self, data):
        if self.in_data:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.in_data:
            self.in_data = False


def vimeo_id(url):
    if not isinstance(url, str):
        return None
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https"):
        return None
    if parsed.hostname in ("vimeo.com", "www.vimeo.com"):
        match = re.fullmatch(r"/(\d+)(?:/[a-zA-Z0-9]+)?/?", parsed.path)
    elif parsed.hostname == "player.vimeo.com":
        match = re.fullmatch(r"/video/(\d+)/?", parsed.path)
    else:
        return None
    return match.group(1) if match else None


def fetch_vimeo_title(url, video_id):
    endpoint = "https://vimeo.com/api/oembed.json?" + urllib.parse.urlencode({"url": url})
    request = urllib.request.Request(endpoint, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            metadata = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        error.close()
        raise RuntimeError(
            "Cannot retrieve public Vimeo metadata for {0}: HTTP {1}".format(video_id, error.code)
        ) from error
    except urllib.error.URLError as error:
        raise RuntimeError(
            "Cannot retrieve public Vimeo metadata for {0}: {1}".format(video_id, error.reason)
        ) from error
    except (UnicodeError, json.JSONDecodeError) as error:
        raise RuntimeError("Invalid Vimeo metadata for {0}".format(video_id)) from error
    if not isinstance(metadata, dict) or str(metadata.get("video_id")) != video_id:
        raise RuntimeError("Vimeo metadata does not match video {0}".format(video_id))
    title = metadata.get("title")
    if not isinstance(title, str) or not title.strip():
        raise RuntimeError("Vimeo metadata has no title for video {0}".format(video_id))
    return title.strip()


def discover_from_html(html, course_url):
    parser = NextDataParser()
    parser.feed(html)
    if not parser.parts:
        raise RuntimeError("Academy page does not contain public resource data")
    try:
        resource = json.loads("".join(parser.parts))["props"]["pageProps"]["resource"]
        if resource["accessPolicy"] != "webAccess" or resource["gatePolicy"] is not None:
            raise RuntimeError("Academy resource is not publicly accessible")
        if resource["editorMode"] != "plate":
            raise RuntimeError("Unsupported Academy resource content format")
        title = resource["title"]
        nodes = json.loads(resource["content"])
    except (KeyError, TypeError, json.JSONDecodeError) as error:
        raise RuntimeError("Invalid or unavailable Academy resource data") from error
    if not isinstance(title, str) or not title.strip() or not isinstance(nodes, list):
        raise RuntimeError("Invalid Academy resource title or content")

    videos = []

    def visit(node):
        if not isinstance(node, dict):
            raise RuntimeError("Invalid Academy content node")
        node_type = node.get("type")
        url = node.get("url") or node.get("src")
        video_id = vimeo_id(url)
        if video_id and node_type in ("video", "media_embed", "iframe"):
            video_title = node.get("title")
            if not isinstance(video_title, str) or not video_title.strip():
                video_title = fetch_vimeo_title(url, video_id)
            videos.append({
                "title": video_title.strip(),
                "id": video_id,
                "url": url,
                "parent_course": {"title": title, "url": course_url},
            })
        elif video_id and node_type not in ("a", "link"):
            raise RuntimeError("Unsupported Vimeo content node: {0}".format(node_type))
        elif isinstance(url, str) and node_type in ("video", "media_embed", "iframe"):
            hostname = urllib.parse.urlsplit(url).hostname
            if hostname in ("vimeo.com", "www.vimeo.com", "player.vimeo.com"):
                raise RuntimeError("Unsupported Vimeo embed URL: {0}".format(url))
        children = node.get("children", [])
        if not isinstance(children, list):
            raise RuntimeError("Invalid Academy content children")
        for child in children:
            visit(child)

    for node in nodes:
        visit(node)
    return {
        "course": {"title": title, "url": course_url},
        "status": "videos_found" if videos else "no_vimeo_embeds_found",
        "videos": videos,
    }


def discover_course(course_url):
    request = urllib.request.Request(course_url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            html = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        raise RuntimeError("Academy request failed with HTTP {0}".format(error.code)) from error
    except urllib.error.URLError as error:
        raise RuntimeError("Academy request failed: {0}".format(error.reason)) from error
    return discover_from_html(html, course_url)


def course_identity(course_url):
    try:
        parsed = urllib.parse.urlsplit(course_url)
        if (parsed.scheme.lower() != "https" or parsed.hostname != "academy.openai.com"
                or parsed.username is not None or parsed.password is not None
                or parsed.port not in (None, 443) or not parsed.path.strip("/")):
            raise ValueError
    except ValueError as error:
        raise RuntimeError("Provide a valid HTTPS OpenAI Academy resource URL") from error
    return "https://academy.openai.com" + parsed.path.rstrip("/")


def course_output_path(course_url):
    identity = course_identity(course_url)
    slug = identity.rsplit("/", 1)[-1]
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", slug).strip("-")[:80] or "course"
    if slug.upper() in ("CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4",
                        "COM5", "COM6", "COM7", "COM8", "COM9", "LPT1", "LPT2",
                        "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"):
        slug = "course-" + slug
    path = COURSES_DIR / (slug + ".json")

    def matches_existing(candidate):
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
            return course_identity(data["course"]["url"]) == identity
        except (KeyError, TypeError, json.JSONDecodeError, RuntimeError) as error:
            raise RuntimeError("Cannot identify existing course file: {0}".format(candidate)) from error

    matches = [candidate for candidate in sorted(COURSES_DIR.glob("*.json"))
               if matches_existing(candidate)]
    if len(matches) > 1:
        raise RuntimeError("Multiple output files match this course; choose one with --output")
    if matches:
        return matches[0]
    if path.exists():
        digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        path = COURSES_DIR / ("{0}-{1}.json".format(slug, digest))
        if path.exists():
            raise RuntimeError("Course output path conflicts with another course: {0}".format(path))
    return path


def confirm_overwrite(path):
    while True:
        try:
            answer = input("{0} already exists. Rerun and overwrite it? [y/N] ".format(path))
        except EOFError as error:
            raise RuntimeError("Cannot confirm overwrite without input") from error
        answer = answer.strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("", "n", "no"):
            return False
        print("Please enter y or n.")


def main():
    parser = argparse.ArgumentParser(description="Discover public Vimeo embeds in the Academy resource")
    parser.add_argument("url", help="Public OpenAI Academy resource URL")
    parser.add_argument("--output", type=Path, help="Override the output JSON path")
    args = parser.parse_args()
    try:
        course_identity(args.url)
        output = args.output if args.output is not None else course_output_path(args.url)
        if output.exists() and not confirm_overwrite(output):
            print("Skipped: {0}".format(output))
            return 0
        result = discover_course(args.url)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except (OSError, UnicodeError, RuntimeError) as error:
        print("ERROR: {0}".format(error), file=sys.stderr)
        return 1
    print("Discovery: {0} ({1} Vimeo embeds)".format(result["status"], len(result["videos"])))
    print("Output: {0}".format(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
