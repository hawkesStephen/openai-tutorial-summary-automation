import argparse
import hashlib
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable, Optional


DEFAULT_MODEL = "gpt-4.1-mini"
PROJECT_ROOT = Path(__file__).resolve().parent.parent


SUMMARY_FIELDS = (
    "executive_summary",
    "detailed_summary",
    "key_learning_points",
    "practical_applications",
    "important_terminology",
    "prompts_and_examples",
    "timestamped_outline",
)


def load_dotenv(path: Optional[Path] = None) -> None:
    env_path = path or PROJECT_ROOT / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


def build_prompt(transcript: str, video_title: Optional[str] = None) -> str:
    title_instruction = ""
    if video_title:
        title_instruction = "\nVideo title: {0}".format(video_title)

    return """You are summarizing an educational video transcript.
{title_instruction}

Requirements:
- Base every statement on the transcript.
- Do not invent facts, examples, demonstrations, or prompts.
- Clearly label any interpretation or inference as an inference.
- Preserve technical accuracy and avoid unnecessary repetition.
- Include enough detail that a reader can learn the material without watching the video.
- Extract actual prompts as quoted transcript text. Distinguish actual examples from prompts suggested by the summary.
- Where timestamps are available, associate outline sections with transcript timestamps.
- Return only valid JSON.

Use this exact JSON object structure:
{{
  "executive_summary": "string",
  "detailed_summary": [
    {{"topic": "string", "explanation": "string", "timestamps": ["00:00:00.000"]}}
  ],
  "key_learning_points": ["string"],
  "practical_applications": ["string"],
  "important_terminology": [
    {{"term": "string", "definition": "string", "timestamps": ["00:00:00.000"]}}
  ],
  "prompts_and_examples": {{
    "actual_prompts": [
      {{"prompt": "quoted transcript text", "timestamps": ["00:00:00.000"], "context": "string"}}
    ],
    "actual_examples": ["string"],
    "suggested_prompts": ["string"]
  }},
  "timestamped_outline": [
    {{"section": "string", "start": "00:00:00.000", "summary": "string"}}
  ]
}}

Transcript:
<<<TRANSCRIPT>>>
{transcript}
<<<END TRANSCRIPT>>>
""".format(title_instruction=title_instruction, transcript=transcript)


def load_structured_transcript(input_path: Path) -> str:
    text = input_path.read_text(encoding="utf-8")
    if input_path.suffix.lower() == ".json":
        data = json.loads(text)
        paragraphs = data.get("paragraphs")
        if paragraphs:
            return "\n\n".join(
                "{0}{1}".format(
                    "[{0}] ".format(paragraph["start"]) if paragraph.get("start") else "",
                    paragraph["text"],
                )
                for paragraph in paragraphs
            )
        if data.get("cues"):
            return "\n".join(
                "{0}{1}".format(
                    "[{0}] ".format(cue["start"]) if cue.get("start") else "",
                    cue["text"],
                )
                for cue in data["cues"]
            )
    return text


def validate_summary(summary: dict) -> dict:
    strings = [str]
    shape = {
        "executive_summary": str,
        "detailed_summary": [{"topic": str, "explanation": str, "timestamps": strings}],
        "key_learning_points": strings,
        "practical_applications": strings,
        "important_terminology": [{"term": str, "definition": str, "timestamps": strings}],
        "prompts_and_examples": {
            "actual_prompts": [{"prompt": str, "timestamps": strings, "context": str}],
            "actual_examples": strings,
            "suggested_prompts": strings,
        },
        "timestamped_outline": [{"section": str, "start": str, "summary": str}],
    }

    def check(value, expected, path):
        if isinstance(expected, dict):
            if not isinstance(value, dict):
                raise RuntimeError("{0} must be an object".format(path))
            for key, child_shape in expected.items():
                child_path = "{0}.{1}".format(path, key)
                if key not in value:
                    raise RuntimeError("OpenAI summary is missing field: {0}".format(child_path))
                check(value[key], child_shape, child_path)
        elif isinstance(expected, list):
            if not isinstance(value, list):
                raise RuntimeError("{0} must be a list".format(path))
            for index, item in enumerate(value):
                check(item, expected[0], "{0}[{1}]".format(path, index))
        elif not isinstance(value, expected):
            raise RuntimeError("{0} must be a string".format(path))

    check(summary, shape, "summary")

    return summary


def call_openai(
    prompt: str,
    model: str = DEFAULT_MODEL,
    api_key: Optional[str] = None,
    timeout: int = 120,
    schema: Optional[dict] = None,
    schema_name: str = "video_summary",
    validator: Callable[[dict], dict] = validate_summary,
) -> dict:
    load_dotenv()
    api_key = api_key or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Add it to the repository .env file."
        )

    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    body = {
        "model": model,
        "input": prompt,
        "text": {
            "format": {
                "type": "json_schema",
                "name": "video_summary",
                "strict": True,
                "schema": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": list(SUMMARY_FIELDS),
                    "properties": {
                        "executive_summary": {"type": "string"},
                        "detailed_summary": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["topic", "explanation", "timestamps"],
                                "properties": {
                                    "topic": {"type": "string"},
                                    "explanation": {"type": "string"},
                                    "timestamps": {"type": "array", "items": {"type": "string"}},
                                },
                            },
                        },
                        "key_learning_points": {"type": "array", "items": {"type": "string"}},
                        "practical_applications": {"type": "array", "items": {"type": "string"}},
                        "important_terminology": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["term", "definition", "timestamps"],
                                "properties": {
                                    "term": {"type": "string"},
                                    "definition": {"type": "string"},
                                    "timestamps": {"type": "array", "items": {"type": "string"}},
                                },
                            },
                        },
                        "prompts_and_examples": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["actual_prompts", "actual_examples", "suggested_prompts"],
                            "properties": {
                                "actual_prompts": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "additionalProperties": False,
                                        "required": ["prompt", "timestamps", "context"],
                                        "properties": {
                                            "prompt": {"type": "string"},
                                            "timestamps": {"type": "array", "items": {"type": "string"}},
                                            "context": {"type": "string"},
                                        },
                                    },
                                },
                                "actual_examples": {"type": "array", "items": {"type": "string"}},
                                "suggested_prompts": {"type": "array", "items": {"type": "string"}},
                            },
                        },
                        "timestamped_outline": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["section", "start", "summary"],
                                "properties": {
                                    "section": {"type": "string"},
                                    "start": {"type": "string"},
                                    "summary": {"type": "string"},
                                },
                            },
                        },
                    },
                },
            },
        },
        "store": False,
    }
    if schema is not None:
        body["text"]["format"]["schema"] = schema
        body["text"]["format"]["name"] = schema_name

    request = urllib.request.Request(
        base_url + "/responses",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError("OpenAI API HTTP {0}: {1}".format(error.code, details)) from error
    except urllib.error.URLError as error:
        raise RuntimeError("OpenAI API request failed: {0}".format(error.reason)) from error

    if payload.get("status") in ("incomplete", "failed", "cancelled"):
        raise RuntimeError("OpenAI response status: {0}".format(payload["status"]))

    output_text = payload.get("output_text")
    if not output_text:
        parts = []
        for item in payload.get("output", []):
            if item.get("type") != "message":
                continue
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    parts.append(content.get("text", ""))
        output_text = "".join(parts)

    if not output_text:
        raise RuntimeError("OpenAI response contained no text output")

    try:
        return validator(json.loads(output_text))
    except json.JSONDecodeError as error:
        raise RuntimeError("OpenAI response was not valid JSON: {0}".format(error)) from error


def render_markdown(summary: dict, video_title: Optional[str] = None) -> str:
    lines = ["# Video Summary"]
    if video_title:
        lines[0] = "# " + video_title

    lines.extend(["", "## Executive summary", "", summary["executive_summary"]])

    lines.extend(["", "## Detailed summary"])
    for section in summary["detailed_summary"]:
        lines.extend(["", "### " + section["topic"], "", section["explanation"]])
        if section.get("timestamps"):
            lines.append("\nTimestamps: " + ", ".join(section["timestamps"]))

    lines.extend(["", "## Key learning points"])
    lines.extend("- " + point for point in summary["key_learning_points"])

    lines.extend(["", "## Practical applications"])
    lines.extend("- " + point for point in summary["practical_applications"])

    lines.extend(["", "## Important terminology"])
    for item in summary["important_terminology"]:
        timestamps = ""
        if item.get("timestamps"):
            timestamps = " ({0})".format(", ".join(item["timestamps"]))
        lines.extend(["", "- **{0}**{1}: {2}".format(item["term"], timestamps, item["definition"])])

    examples = summary["prompts_and_examples"]
    lines.extend(["", "## Prompts and examples"])

    lines.extend(["", "### Actual prompts"])
    if examples["actual_prompts"]:
        for item in examples["actual_prompts"]:
            timestamps = ", ".join(item.get("timestamps", []))
            suffix = " [{0}]".format(timestamps) if timestamps else ""
            lines.extend(["", "> " + item["prompt"].replace("\n", "\n> "), "", "Context: " + item["context"] + suffix])
    else:
        lines.extend(["", "No actual prompts were explicitly stated in the transcript."])

    lines.extend(["", "### Actual examples"])
    if examples["actual_examples"]:
        lines.extend("- " + example for example in examples["actual_examples"])
    else:
        lines.extend(["", "None identified."])

    lines.extend(["", "### Suggested prompts"])
    if examples["suggested_prompts"]:
        lines.extend("- " + prompt for prompt in examples["suggested_prompts"])
    else:
        lines.extend(["", "None suggested."])

    lines.extend(["", "## Timestamped outline"])
    for item in summary["timestamped_outline"]:
        lines.extend(["", "- **{0}** — {1}".format(item["start"], item["section"]), "  " + item["summary"]])

    return "\n".join(lines).rstrip() + "\n"


def summarize_transcript(
    input_path: Path,
    output_dir: Path,
    model: str = DEFAULT_MODEL,
    video_title: Optional[str] = None,
    api_key: Optional[str] = None,
    timeout: int = 120,
    transport: Optional[Callable[[str, str], dict]] = None,
) -> dict:
    transcript = load_structured_transcript(input_path)
    prompt = build_prompt(transcript, video_title)

    cache_dir = output_dir / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(
        json.dumps({"model": model, "prompt": prompt}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    cache_path = cache_dir / "{0}.json".format(digest)

    if cache_path.exists():
        summary = validate_summary(json.loads(cache_path.read_text(encoding="utf-8")))
    else:
        if transport is not None:
            summary = validate_summary(transport(prompt, model))
        else:
            summary = call_openai(prompt, model=model, api_key=api_key, timeout=timeout)
        cache_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    stem = input_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "{0}.json".format(stem)
    markdown_path = output_dir / "{0}.md".format(stem)

    json_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    markdown_path.write_text(render_markdown(summary, video_title), encoding="utf-8")

    return {
        "summary": summary,
        "json": json_path,
        "markdown": markdown_path,
        "cache": cache_path,
    }


def main():
    parser = argparse.ArgumentParser(description="Generate a structured summary for one video transcript")
    parser.add_argument("input", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("summaries/videos"))
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--video-title")
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()

    try:
        output = summarize_transcript(
            args.input,
            args.output_dir,
            model=args.model,
            video_title=args.video_title,
            timeout=args.timeout,
        )
    except Exception as error:
        print("ERROR: {0}".format(error))
        return 1

    print("Summary JSON: {0}".format(output["json"]))
    print("Summary Markdown: {0}".format(output["markdown"]))
    print("Cache: {0}".format(output["cache"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
