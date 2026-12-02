import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path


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
    tracks = get_tracks(video_id)
    if not tracks:
        raise RuntimeError("No public text tracks are exposed for this video")

    track = choose_track(tracks)
    if not track:
        raise RuntimeError("No English text track is available")

    track_url = track["url"].replace("\\u0026", "&")
    transcript, response = fetch(track_url)

    output_dir.mkdir(parents=True, exist_ok=True)
    transcript_path = output_dir / "1030188354.vtt"
    transcript_path.write_bytes(transcript)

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
        "content_type": response.get("Content-Type"),
        "output": str(transcript_path),
    }
    metadata_path = output_dir / "1030188354.json"
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    return transcript_path, metadata_path, metadata


def main():
    parser = argparse.ArgumentParser(description="Phase 1 proof of concept: retrieve a Vimeo transcript")
    parser.add_argument("--video-id", default="1030188354")
    parser.add_argument("--output-dir", default="transcripts/original")
    args = parser.parse_args()

    try:
        transcript_path, metadata_path, metadata = retrieve_transcript(
            args.video_id,
            Path(args.output_dir),
        )
    except Exception as error:
        print("ERROR: {0}".format(error), file=sys.stderr)
        return 1

    print("Transcript: {0}".format(transcript_path))
    print("Metadata: {0}".format(metadata_path))
    print("Track: {0}".format(metadata["track"]["label"]))
    print("Bytes: {0}".format(metadata["bytes"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
