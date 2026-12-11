import argparse
import hashlib
import html
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Optional


TIMING_RE = re.compile(
    r"(?P<start>(?:\d{1,2}:)?\d{2}:\d{2}[,.]\d{3})"
    r"\s*-->\s*"
    r"(?P<end>(?:\d{1,2}:)?\d{2}:\d{2}[,.]\d{3})"
)
WEBVTT_VOICE_RE = re.compile(r"<v(?:\s+([^>]+))?>(.*?)</v>", re.DOTALL | re.IGNORECASE)
SPEAKER_RE = re.compile(
    r"^(?P<speaker>[A-Z][A-Za-z0-9_-]*(?:[ ._-]+[A-Z][A-Za-z0-9_-]*){0,2}):\s*(?P<text>.+)$",
    re.DOTALL,
)
HTML_TAG_RE = re.compile(r"<[^>]+>")
PROCESSOR_VERSION = 1


@dataclass(frozen=True)
class Cue:
    start_seconds: Optional[float]
    end_seconds: Optional[float]
    text: str
    speaker: Optional[str] = None


@dataclass(frozen=True)
class Paragraph:
    start_seconds: Optional[float]
    end_seconds: Optional[float]
    text: str
    speaker: Optional[str] = None


def parse_timestamp(value: str) -> float:
    value = value.strip().replace(",", ".")
    parts = value.split(":")
    if len(parts) == 2:
        hours = 0
        minutes, seconds = parts
    elif len(parts) == 3:
        hours, minutes, seconds = parts
    else:
        raise ValueError("Invalid timestamp: {0}".format(value))

    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def format_timestamp(seconds: Optional[float]) -> Optional[str]:
    if seconds is None:
        return None

    total_milliseconds = int(round(seconds * 1000))
    hours, remainder = divmod(total_milliseconds, 3600000)
    minutes, remainder = divmod(remainder, 60000)
    secs, milliseconds = divmod(remainder, 1000)
    return "{0:02d}:{1:02d}:{2:02d}.{3:03d}".format(
        hours, minutes, secs, milliseconds
    )


def clean_text(value: str) -> tuple[str, Optional[str]]:
    value = html.unescape(value)
    speaker = None

    voice_matches = list(WEBVTT_VOICE_RE.finditer(value))
    if voice_matches:
        voices = [match.group(1).strip() for match in voice_matches if match.group(1)]
        if voices:
            speaker = voices[0]
        value = WEBVTT_VOICE_RE.sub(r"\2", value)

    value = HTML_TAG_RE.sub("", value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n{2,}", "\n", value)
    value = " ".join(line.strip() for line in value.splitlines() if line.strip())

    if speaker is None:
        speaker_match = SPEAKER_RE.match(value)
        if speaker_match:
            speaker = speaker_match.group("speaker").strip()
            value = speaker_match.group("text").strip()

    return value.strip(), speaker


def parse_timed_transcript(text: str) -> list[Cue]:
    cues = []
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    index = 0

    while index < len(lines):
        timing_match = TIMING_RE.search(lines[index])
        if not timing_match:
            index += 1
            continue

        index += 1
        caption_lines = []
        while index < len(lines):
            if not lines[index].strip():
                break
            if TIMING_RE.search(lines[index]):
                break
            if lines[index].strip().upper() in {"NOTE", "STYLE", "REGION"}:
                break
            caption_lines.append(lines[index])
            index += 1

        cleaned, speaker = clean_text("\n".join(caption_lines))
        if cleaned:
            cues.append(
                Cue(
                    start_seconds=parse_timestamp(timing_match.group("start")),
                    end_seconds=parse_timestamp(timing_match.group("end")),
                    text=cleaned,
                    speaker=speaker,
                )
            )

        if index < len(lines) and not lines[index].strip():
            index += 1

    return cues


def parse_plain_text(text: str) -> list[Cue]:
    cues = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("\r", "\n")):
        cleaned, speaker = clean_text(block)
        if cleaned:
            cues.append(Cue(None, None, cleaned, speaker))
    return cues


def parse_transcript(path: Path) -> list[Cue]:
    text = path.read_text(encoding="utf-8-sig")
    if TIMING_RE.search(text):
        return parse_timed_transcript(text)
    return parse_plain_text(text)


def longest_word_overlap(left: str, right: str) -> int:
    left_words = left.lower().split()
    right_words = right.lower().split()
    maximum = min(len(left_words), len(right_words), 12)

    for size in range(maximum, 0, -1):
        if left_words[-size:] == right_words[:size]:
            return size
    return 0


def deduplicate_cues(cues: Iterable[Cue]) -> list[Cue]:
    deduplicated = []

    for cue in cues:
        text = cue.text
        if deduplicated:
            previous = deduplicated[-1]

            if text.lower() == previous.text.lower():
                continue

            overlap = longest_word_overlap(previous.text, text)
            if overlap:
                words = text.split()
                text = " ".join(words[overlap:]).strip()
                if not text:
                    continue

        deduplicated.append(
            Cue(
                start_seconds=cue.start_seconds,
                end_seconds=cue.end_seconds,
                text=text,
                speaker=cue.speaker,
            )
        )

    return deduplicated


def build_paragraphs(cues: Iterable[Cue]) -> list[Paragraph]:
    paragraphs = []
    current_cues = []

    def close_paragraph():
        if not current_cues:
            return

        starts = [cue.start_seconds for cue in current_cues if cue.start_seconds is not None]
        ends = [cue.end_seconds for cue in current_cues if cue.end_seconds is not None]
        speakers = [cue.speaker for cue in current_cues if cue.speaker]
        paragraphs.append(
            Paragraph(
                start_seconds=min(starts) if starts else None,
                end_seconds=max(ends) if ends else None,
                text=" ".join(cue.text for cue in current_cues),
                speaker=speakers[0] if len(set(speakers)) == 1 else None,
            )
        )
        current_cues.clear()

    previous_end = None
    for cue in cues:
        if current_cues:
            timed_gap = (
                previous_end is not None
                and cue.start_seconds is not None
                and cue.start_seconds - previous_end >= 2.5
            )
            paragraph_too_long = (
                cue.start_seconds is not None
                and current_cues[0].start_seconds is not None
                and cue.start_seconds - current_cues[0].start_seconds >= 20
            )
            current_text = " ".join(item.text for item in current_cues)
            natural_break = (
                (cue.start_seconds is None and len(current_cues) >= 1)
                or (
                    cue.start_seconds is not None
                    and len(current_cues) >= 4
                    and re.search(r"[.!?][\"')\]]?$", current_text)
                )
            )

            if timed_gap or paragraph_too_long or natural_break:
                close_paragraph()

        current_cues.append(cue)
        previous_end = cue.end_seconds

    close_paragraph()
    return paragraphs


def cue_to_json(cue: Cue) -> dict:
    return {
        "start_seconds": cue.start_seconds,
        "end_seconds": cue.end_seconds,
        "start": format_timestamp(cue.start_seconds),
        "end": format_timestamp(cue.end_seconds),
        "text": cue.text,
        "speaker": cue.speaker,
    }


def paragraph_to_json(paragraph: Paragraph) -> dict:
    return {
        "start_seconds": paragraph.start_seconds,
        "end_seconds": paragraph.end_seconds,
        "start": format_timestamp(paragraph.start_seconds),
        "end": format_timestamp(paragraph.end_seconds),
        "text": paragraph.text,
        "speaker": paragraph.speaker,
    }


def render_clean_text(paragraphs: Iterable[Paragraph]) -> str:
    lines = []
    for paragraph in paragraphs:
        prefix = ""
        if paragraph.start_seconds is not None:
            prefix = "[{0}] ".format(format_timestamp(paragraph.start_seconds))
        if paragraph.speaker:
            prefix += "{0}: ".format(paragraph.speaker)
        lines.append(prefix + paragraph.text)
    return "\n\n".join(lines) + "\n"


def process_transcript(
    input_path: Path,
    output_dir: Path,
) -> dict:
    source_cues = parse_transcript(input_path)
    cleaned_cues = deduplicate_cues(source_cues)
    paragraphs = build_paragraphs(cleaned_cues)

    stem = input_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)
    cleaned_path = output_dir / "{0}.txt".format(stem)
    json_path = output_dir / "{0}.json".format(stem)

    cleaned_path.write_text(render_clean_text(paragraphs), encoding="utf-8")

    result = {
        "source": str(input_path),
        "source_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
        "processor_version": PROCESSOR_VERSION,
        "source_format": input_path.suffix.lower().lstrip(".") or "text",
        "cleaned_text": str(cleaned_path),
        "cues": [cue_to_json(cue) for cue in cleaned_cues],
        "paragraphs": [paragraph_to_json(paragraph) for paragraph in paragraphs],
        "statistics": {
            "source_cues": len(source_cues),
            "cleaned_cues": len(cleaned_cues),
            "paragraphs": len(paragraphs),
            "duplicate_cues_removed": len(source_cues) - len(cleaned_cues),
        },
    }
    json_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"cleaned_text": cleaned_path, "json": json_path, "result": result}


def main():
    parser = argparse.ArgumentParser(description="Clean and structure transcript files")
    parser.add_argument("input", type=Path)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("transcripts/cleaned"),
    )
    args = parser.parse_args()

    output = process_transcript(args.input, args.output_dir)
    result = output["result"]
    print("Cleaned text: {0}".format(output["cleaned_text"]))
    print("Structured JSON: {0}".format(output["json"]))
    print(
        "Cues: {0} -> {1}; paragraphs: {2}".format(
            result["statistics"]["source_cues"],
            result["statistics"]["cleaned_cues"],
            result["statistics"]["paragraphs"],
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
