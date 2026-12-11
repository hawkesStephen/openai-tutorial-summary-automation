import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Callable, Optional

from modules.summarizer import (
    DEFAULT_MODEL, call_openai, render_markdown as render_video_markdown, validate_summary,
)


def object_schema(properties):
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


STRING = {"type": "string"}
REFERENCE = object_schema({
    "video_id": STRING,
    "timestamps": {"type": "array", "items": STRING},
})
POINT = object_schema({
    "text": STRING,
    "references": {"type": "array", "items": REFERENCE},
})
TERMINOLOGY = object_schema({
    "term": STRING,
    "definition": STRING,
    "references": {"type": "array", "items": REFERENCE},
})
SYNTHESIS_SCHEMA = object_schema({
    "description": STRING,
    "learning_objectives": {"type": "array", "items": POINT},
    "shared_concepts": {"type": "array", "items": POINT},
    "combined_learning_points": {"type": "array", "items": POINT},
    "practical_applications": {"type": "array", "items": POINT},
    "important_terminology": {"type": "array", "items": TERMINOLOGY},
    "recommended_next_steps": {"type": "array", "items": POINT},
    "connections_and_overlaps": {"type": "array", "items": POINT},
    "final_course_summary": STRING,
})


def validate_synthesis(value):
    def check(item, schema, path):
        kind = schema["type"]
        if kind == "object":
            if not isinstance(item, dict):
                raise RuntimeError("{0} must be an object".format(path))
            expected = set(schema["required"])
            missing = expected - item.keys()
            extra = item.keys() - expected
            if missing:
                raise RuntimeError("{0} is missing field: {1}".format(path, sorted(missing)[0]))
            if extra:
                raise RuntimeError("{0} has unexpected field: {1}".format(path, sorted(extra)[0]))
            for key, child in schema["properties"].items():
                check(item[key], child, path + "." + key)
        elif kind == "array":
            if not isinstance(item, list):
                raise RuntimeError("{0} must be a list".format(path))
            for index, child in enumerate(item):
                check(child, schema["items"], "{0}[{1}]".format(path, index))
        elif not isinstance(item, str):
            raise RuntimeError("{0} must be a string".format(path))

    check(value, SYNTHESIS_SCHEMA, "synthesis")
    return value


def validate_course(course):
    if not isinstance(course, dict) or not isinstance(course.get("course"), dict):
        raise RuntimeError("Invalid course discovery record")
    metadata = course["course"]
    if not isinstance(metadata.get("title"), str) or not metadata["title"].strip():
        raise RuntimeError("Course discovery record has no title")
    videos = course.get("videos")
    if not isinstance(videos, list):
        raise RuntimeError("Course discovery record has no video list")
    expected_status = "videos_found" if videos else "no_vimeo_embeds_found"
    if course.get("status") != expected_status:
        raise RuntimeError("Course discovery status does not match its videos")
    for video in videos:
        if not isinstance(video, dict):
            raise RuntimeError("Invalid course video")
        video_id = video.get("id")
        title = video.get("title")
        if not isinstance(video_id, str) or not re.fullmatch(r"[0-9]+", video_id):
            raise RuntimeError("Invalid Vimeo video ID: {0}".format(video_id))
        if not isinstance(title, str) or not title.strip():
            raise RuntimeError("Missing title for video {0}".format(video_id))
    return metadata, videos


def load_inputs(course_path: Path, summaries_dir: Path):
    course = json.loads(course_path.read_text(encoding="utf-8"))
    metadata, videos = validate_course(course)
    if not videos:
        raise RuntimeError("No Vimeo videos found; course synthesis is unavailable")
    inputs = []
    for video in videos:
        video_id = video["id"]
        title = video["title"]
        path = summaries_dir / (video_id + ".json")
        if not path.is_file():
            raise RuntimeError("Missing summary for video {0}: {1}".format(video_id, path))
        try:
            summary = validate_summary(json.loads(path.read_text(encoding="utf-8")))
        except (ValueError, RuntimeError) as error:
            raise RuntimeError("Invalid summary for video {0}: {1}".format(video_id, error)) from error
        inputs.append({"id": video_id, "title": title, "summary": summary})
    return metadata, inputs


def build_prompt(metadata, videos):
    sources = []
    for video in videos:
        summary = dict(video["summary"])
        examples = dict(summary["prompts_and_examples"])
        examples.pop("suggested_prompts")
        summary["prompts_and_examples"] = examples
        sources.append({"id": video["id"], "title": video["title"], "summary": summary})
    return """Synthesize this educational course using only the supplied course metadata,
discovered video titles, and transcript-derived video summaries. Do not invent facts,
examples, objectives, or connections. Exclude unsupported claims; use empty lists
where evidence is absent. Describe the course only from available evidence.
Recommended next steps must be clearly framed as suggestions, not course content.
Use references with the supplied video IDs and exact source timestamps where useful.
Only identify shared concepts or connections when supported by multiple videos.
Return the requested JSON.

Course and source videos:
{0}""".format(json.dumps({"course": metadata, "videos": sources}, ensure_ascii=False, sort_keys=True))


def validate_references(synthesis, videos):
    timestamps = {}
    for video in videos:
        summary = video["summary"]
        found = set()
        for section in summary["detailed_summary"] + summary["important_terminology"]:
            found.update(section["timestamps"])
        for prompt in summary["prompts_and_examples"]["actual_prompts"]:
            found.update(prompt["timestamps"])
        found.update(item["start"] for item in summary["timestamped_outline"])
        timestamps.setdefault(video["id"], set()).update(found)
    for key, items in synthesis.items():
        if not isinstance(items, list):
            continue
        for item in items:
            for reference in item["references"]:
                video_id = reference["video_id"]
                if video_id not in timestamps:
                    raise RuntimeError("Unknown video reference: {0}".format(video_id))
                for timestamp in reference["timestamps"]:
                    if timestamp not in timestamps[video_id]:
                        raise RuntimeError("Unknown timestamp {0} for video {1}".format(timestamp, video_id))


def render_markdown(result):
    lines = ["# " + result["course"]["title"], "", "## Course description", "",
             result["synthesis"]["description"], "", "## Individual video summaries"]
    for video in result["videos"]:
        lines.extend(["", "### {0} ({1})".format(video["title"], video["id"])])
        for line in render_video_markdown(video["summary"], video["title"]).splitlines()[1:]:
            lines.append("##" + line if line.startswith("#") else line)
    headings = (
        ("learning_objectives", "Overall learning objectives"),
        ("shared_concepts", "Key concepts shared across videos"),
        ("combined_learning_points", "Combined learning points"),
        ("practical_applications", "Practical applications"),
        ("important_terminology", "Important terminology"),
        ("recommended_next_steps", "Recommended next steps"),
        ("connections_and_overlaps", "Connections and overlaps between videos"),
    )
    titles = {video["id"]: video["title"] for video in result["videos"]}
    for key, heading in headings:
        lines.extend(["", "## " + heading, ""])
        for item in result["synthesis"][key]:
            text = item["text"] if key != "important_terminology" else (
                "**{0}**: {1}".format(item["term"], item["definition"]))
            refs = []
            for ref in item["references"]:
                label = "{0} ({1})".format(titles[ref["video_id"]], ref["video_id"])
                if ref["timestamps"]:
                    label += ": " + ", ".join(ref["timestamps"])
                refs.append(label)
            lines.append("- " + text + (" [" + "; ".join(refs) + "]" if refs else ""))
    lines.extend(["", "## Final course summary", "", result["synthesis"]["final_course_summary"]])
    return "\n".join(lines).rstrip() + "\n"


def synthesize_course(
    course_path: Path,
    summaries_dir: Path,
    output_dir: Path = Path("summaries/courses"),
    model: str = DEFAULT_MODEL,
    api_key: Optional[str] = None,
    timeout: int = 120,
    transport: Optional[Callable[[str, str], dict]] = None,
) -> dict:
    metadata, videos = load_inputs(course_path, summaries_dir)
    prompt = build_prompt(metadata, videos)
    digest = hashlib.sha256(json.dumps({
        "model": model, "prompt": prompt, "schema": SYNTHESIS_SCHEMA,
    }, sort_keys=True).encode("utf-8")).hexdigest()
    cache_path = output_dir / "cache" / (digest + ".json")
    if cache_path.exists():
        synthesis = validate_synthesis(json.loads(cache_path.read_text(encoding="utf-8")))
    elif transport is not None:
        synthesis = validate_synthesis(transport(prompt, model))
    else:
        synthesis = call_openai(prompt, model=model, api_key=api_key, timeout=timeout,
                                schema=SYNTHESIS_SCHEMA, schema_name="course_synthesis",
                                validator=validate_synthesis)
    validate_references(synthesis, videos)
    if not cache_path.exists():
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(synthesis, indent=2, ensure_ascii=False), encoding="utf-8")
    result = {"course": metadata, "videos": videos, "synthesis": synthesis}
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / (course_path.stem + ".json")
    markdown_path = output_dir / (course_path.stem + ".md")
    json_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    markdown_path.write_text(render_markdown(result), encoding="utf-8")
    return {"result": result, "json": json_path, "markdown": markdown_path, "cache": cache_path}


def main():
    parser = argparse.ArgumentParser(description="Synthesize summaries of a discovered course")
    parser.add_argument("course", type=Path)
    parser.add_argument("--summaries-dir", type=Path, default=Path("summaries/videos"))
    parser.add_argument("--output-dir", type=Path, default=Path("summaries/courses"))
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    try:
        output = synthesize_course(args.course, args.summaries_dir, args.output_dir,
                                   model=args.model, timeout=args.timeout)
    except (OSError, UnicodeError, ValueError, RuntimeError) as error:
        print("ERROR: {0}".format(error), file=sys.stderr)
        return 1
    print("Course JSON: {0}\nCourse Markdown: {1}\nCache: {2}".format(
        output["json"], output["markdown"], output["cache"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
