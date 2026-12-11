import argparse
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from modules import course_discovery, course_synthesis, summarizer, transcript_processor


VIMEO_PAGE = "https://vimeo.com/{video_id}"


def fetch(url):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "text/html,application/xhtml+xml,application/json,text/vtt",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read(), response.headers


def extract_player_hash(html):
    for marker in (
        "property=\"og:video:secure_url\"",
        "name=\"twitter:player\"",
    ):
        start = html.find(marker)
        if start >= 0:
            content_start = html.find("content=", start)
            if content_start >= 0:
                quote = html[content_start + len("content="):content_start + len("content=") + 1]
                if quote in ('"', "'"):
                    end = html.find(quote, content_start + len("content=") + 1)
                    if end >= 0:
                        url = html[content_start + len("content=") + 1:end]
                        return urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("h", [None])[0]

    return None


def extract_player_config(html):
    marker = "window.playerConfig = "
    start = html.find(marker)
    if start < 0:
        return None

    start = html.find("{", start)
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(html)):
        char = html[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        else:
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return json.loads(html[start:index + 1])

    return None


def get_tracks(video_id):
    page, _ = fetch(VIMEO_PAGE.format(video_id=video_id))
    page_text = page.decode("utf-8", errors="replace")
    player_hash = extract_player_hash(page_text)

    player_url = "https://player.vimeo.com/video/{video_id}".format(video_id=video_id)
    if player_hash:
        player_url += "?h=" + player_hash

    player_html, _ = fetch(player_url)
    config = extract_player_config(player_html.decode("utf-8", errors="replace"))
    if not config:
        raise RuntimeError("Vimeo player configuration was not found")

    return config.get("text_tracks", config.get("request", {}).get("text_tracks", []))


def choose_track(tracks, language="en"):
    for track in tracks:
        if track.get("lang", "").lower().split("-", 1)[0] == language:
            return track
    return None


def retrieve_transcript(video_id, output_dir):
    if not isinstance(video_id, str) or not re.fullmatch(r"[0-9]+", video_id):
        raise ValueError("Vimeo video ID must contain only digits")
    transcript_path = output_dir / (video_id + ".vtt")
    metadata_path = output_dir / (video_id + ".json")
    if transcript_path.exists() or metadata_path.exists():
        try:
            if not transcript_path.is_file() or not metadata_path.is_file():
                raise RuntimeError("Incomplete cached transcript for video {0}".format(video_id))
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            transcript = transcript_path.read_bytes()
            if (not isinstance(metadata, dict) or metadata.get("video_id") != video_id
                    or metadata.get("bytes") != len(transcript)
                    or (metadata.get("sha256") is not None
                        and metadata["sha256"] != hashlib.sha256(transcript).hexdigest())):
                raise RuntimeError("Invalid cached transcript metadata for video {0}".format(video_id))
            validate_vtt(transcript, video_id)
        except (json.JSONDecodeError, UnicodeError, RuntimeError) as error:
            print("WARNING: Transcript cache check failed: {0}. "
                  "Refreshing will overwrite the transcript and metadata.".format(error), file=sys.stderr)
            existing_path = transcript_path if transcript_path.exists() else metadata_path
            if not course_discovery.confirm_overwrite(existing_path):
                raise RuntimeError("Transcript cache refresh declined for video {0}".format(video_id))
        else:
            return transcript_path, metadata_path, metadata

    tracks = get_tracks(video_id)
    if not tracks:
        raise RuntimeError("No public text tracks are exposed for this video")

    track = choose_track(tracks)
    if not track:
        raise RuntimeError("No English text track is available")

    track_url = track["url"].replace("\\u0026", "&")
    transcript, response = fetch(track_url)
    validate_vtt(transcript, video_id)

    metadata = {
        "video_id": video_id,
        "video_url": VIMEO_PAGE.format(video_id=video_id),
        "track": {
            "id": track["id"],
            "lang": track["lang"],
            "label": track["label"],
            "kind": track["kind"],
            "provenance": track.get("provenance"),
        },
        "available_tracks": [
            {
                "id": item["id"],
                "lang": item["lang"],
                "label": item["label"],
                "kind": item["kind"],
                "provenance": item.get("provenance"),
            }
            for item in tracks
        ],
        "retrieval_method": "public Vimeo caption resource",
        "bytes": len(transcript),
        "sha256": hashlib.sha256(transcript).hexdigest(),
        "content_type": response.get("Content-Type"),
        "output": str(transcript_path),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    transcript_path.write_bytes(transcript)
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    return transcript_path, metadata_path, metadata


def validate_vtt(content, video_id):
    text = content.decode("utf-8-sig")
    if not text.startswith("WEBVTT") or not transcript_processor.parse_timed_transcript(text):
        raise RuntimeError("No usable VTT transcript for video {0}".format(video_id))


def process_cached(input_path, output_dir):
    json_path = output_dir / (input_path.stem + ".json")
    text_path = output_dir / (input_path.stem + ".txt")
    digest = hashlib.sha256(input_path.read_bytes()).hexdigest()
    if json_path.is_file() and text_path.is_file():
        data = json.loads(json_path.read_text(encoding="utf-8"))
        if (isinstance(data, dict) and data.get("source_sha256") == digest
                and data.get("processor_version") == transcript_processor.PROCESSOR_VERSION
                and isinstance(data.get("paragraphs"), list) and data["paragraphs"]):
            return json_path
    result = transcript_processor.process_transcript(input_path, output_dir)
    if not result["result"]["paragraphs"]:
        raise RuntimeError("Transcript contains no usable text: {0}".format(input_path))
    return result["json"]


def run_course(url, model):
    course_discovery.course_identity(url)
    course_path = course_discovery.course_output_path(url)
    if course_path.exists():
        course = json.loads(course_path.read_text(encoding="utf-8"))
        print("Using existing discovery: {0}".format(course_path))
    else:
        course = course_discovery.discover_course(url)
        course_path.parent.mkdir(parents=True, exist_ok=True)
        course_path.write_text(json.dumps(course, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("Discovery: {0}".format(course_path))
    _, videos = course_synthesis.validate_course(course)
    if not videos:
        print("No Vimeo videos found; skipping transcript retrieval and synthesis.")
        return
    for video in videos:
        video_id = video["id"]
        title = video["title"]
        try:
            transcript, _, _ = retrieve_transcript(video_id, Path("transcripts") / "original")
            cleaned = process_cached(transcript, Path("transcripts") / "cleaned")
            summary = summarizer.summarize_transcript(
                cleaned, Path("summaries") / "videos", model=model, video_title=title)
        except (OSError, UnicodeError, ValueError, KeyError, RuntimeError) as error:
            raise RuntimeError("Video {0} ({1}): {2}".format(video_id, title, error)) from error
        print("Video summary: {0}".format(summary["json"]))
    output = course_synthesis.synthesize_course(
        course_path, Path("summaries") / "videos", model=model)
    print("Course JSON: {0}\nCourse Markdown: {1}".format(output["json"], output["markdown"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Discover, process, and summarize Academy videos")
    commands = parser.add_subparsers(dest="command", required=True)
    retrieve = commands.add_parser("retrieve", help="Retrieve public Vimeo captions")
    retrieve.add_argument("--video-id", required=True)
    retrieve.add_argument("--output-dir", type=Path, default=Path("transcripts") / "original")
    process = commands.add_parser("process", help="Clean a transcript")
    process.add_argument("input", type=Path)
    process.add_argument("--output-dir", type=Path, default=Path("transcripts") / "cleaned")
    summarize = commands.add_parser("summarize", help="Summarize a cleaned transcript")
    summarize.add_argument("input", type=Path)
    summarize.add_argument("--video-title")
    summarize.add_argument("--output-dir", type=Path, default=Path("summaries") / "videos")
    summarize.add_argument("--model", default=summarizer.DEFAULT_MODEL)
    discover = commands.add_parser("discover", help="Discover videos in an Academy resource")
    discover.add_argument("url")
    discover.add_argument("--output", type=Path)
    synthesize = commands.add_parser("synthesize", help="Synthesize video summaries")
    synthesize.add_argument("course", type=Path)
    synthesize.add_argument("--summaries-dir", type=Path, default=Path("summaries") / "videos")
    synthesize.add_argument("--output-dir", type=Path, default=Path("summaries") / "courses")
    synthesize.add_argument("--model", default=summarizer.DEFAULT_MODEL)
    run = commands.add_parser("run", help="Run the complete course workflow")
    run.add_argument("url")
    run.add_argument("--model", default=summarizer.DEFAULT_MODEL)
    args = parser.parse_args(argv)
    try:
        if args.command == "retrieve":
            transcript, metadata, _ = retrieve_transcript(args.video_id, args.output_dir)
            print("Transcript: {0}\nMetadata: {1}".format(transcript, metadata))
        elif args.command == "process":
            output = transcript_processor.process_transcript(args.input, args.output_dir)
            print("Cleaned text: {0}\nStructured JSON: {1}".format(output["cleaned_text"], output["json"]))
        elif args.command == "summarize":
            output = summarizer.summarize_transcript(
                args.input, args.output_dir, model=args.model, video_title=args.video_title)
            print("Summary JSON: {0}\nSummary Markdown: {1}".format(output["json"], output["markdown"]))
        elif args.command == "discover":
            course_discovery.course_identity(args.url)
            output_path = args.output if args.output is not None else course_discovery.course_output_path(args.url)
            if output_path.exists() and not course_discovery.confirm_overwrite(output_path):
                print("Skipped: {0}".format(output_path))
                return 0
            result = course_discovery.discover_course(args.url)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print("Discovery: {0} ({1} Vimeo embeds)\nOutput: {2}".format(
                result["status"], len(result["videos"]), output_path))
        elif args.command == "synthesize":
            output = course_synthesis.synthesize_course(
                args.course, args.summaries_dir, args.output_dir, model=args.model)
            print("Course JSON: {0}\nCourse Markdown: {1}".format(output["json"], output["markdown"]))
        else:
            run_course(args.url, args.model)
    except (OSError, UnicodeError, ValueError, KeyError, RuntimeError) as error:
        print("ERROR: {0}".format(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
