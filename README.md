# openai-tutorial-summary-automation

Discover public OpenAI Academy resource videos, retrieve their public Vimeo
captions, and create video and course summaries. Python and the standard library
are sufficient; no additional packages are required.

## Setup

Set `OPENAI_API_KEY` in the environment or in an ignored `.env` file at the
repository root:

```dotenv
OPENAI_API_KEY=your-api-key-here
```

Existing environment variables take precedence over `.env`. Optionally set
`OPENAI_BASE_URL` to a compatible Responses API base URL. Summarization and
synthesis default to `gpt-4.1-mini`; use `--model` to select another model.
Discovery, retrieval, processing, cached summaries, and the test suite do not
require an API key.

## Commands

Run commands from the repository root:

```bash
python main.py retrieve --video-id 1030188354 --output-dir transcripts/original
python main.py process transcripts/original/1030188354.vtt --output-dir transcripts/cleaned
python main.py summarize transcripts/cleaned/1030188354.json --video-title "Video title"
python main.py discover "https://academy.openai.com/public/clubs/work-users-ynjqu/resources/working-with-files"
python main.py synthesize courses/working-with-files.json --summaries-dir summaries/videos
python main.py run "https://academy.openai.com/public/clubs/work-users-ynjqu/resources/working-with-files"
```

`retrieve` saves a VTT and its retrieval metadata under `transcripts/original/`.
`process` accepts VTT, SRT, or plain text and writes cleaned text and structured
JSON with timestamps under `transcripts/cleaned/`. `summarize` writes a JSON
summary and Markdown under `summaries/videos/`. `discover` writes the course
record under `courses/`; pass `--output` to choose another path. `synthesize`
requires a video summary named `<video-id>.json` for every discovered video.
Its `--output-dir` defaults to `summaries/courses/`.

The complete `run` workflow discovers or reuses the course record, retrieves and
processes each Vimeo transcript, summarizes each video, and synthesizes the
course. It stops with an error identifying the video if captions are unavailable
or inaccessible; it does not produce a partial course synthesis.

Existing direct module commands remain available:

```bash
python -m modules.transcript_processor transcripts/original/1030188354.vtt
python -m modules.summarizer transcripts/cleaned/1030188354.json --video-title "Video title"
python -m modules.course_discovery "https://academy.openai.com/public/clubs/work-users-ynjqu/resources/working-with-files"
python -m modules.course_synthesis courses/working-with-files.json
```

## Course synthesis

Course synthesis uses the discovery metadata, discovered video titles, and
individual transcript-derived summaries. It preserves course and video titles,
includes individual summaries, learning objectives, shared concepts, learning
points, applications, terminology, suggested next steps, connections, and a
concise final summary. References include video IDs and source timestamps where
available. Suggested prompts from video summaries are not used as source facts.

For a discovery file `courses/<course-slug>.json`, synthesis writes:

- `summaries/courses/<course-slug>.json`
- `summaries/courses/<course-slug>.md`
- `summaries/courses/cache/<digest>.json`

The model response is checked against a strict schema and references are checked
against the supplied video summaries. As with all generated summaries, review
the results against the source material.

## Cache behavior

`run` reuses an existing course discovery record by Academy URL path and does not
refetch it. Use `discover` and confirm overwriting the existing record to refresh
it. Discovery matches URLs ignoring trailing slashes, query strings, and fragments;
different resources with the same slug get distinct output names.

Retrieval reuses an existing VTT and matching metadata rather than requesting
Vimeo again. If the cached transcript or metadata is incomplete or invalid,
the command warns and asks whether to retrieve a replacement and overwrite both
files. Declining or being unable to confirm stops the command without refreshing;
failed download or transcript validation leaves the existing files unchanged.
Remove both files for a particular video to fetch captions again without a
prompt. Processing in `run` reuses cleaned output when the source content and
processor version are unchanged.
Video summary caches depend on transcript text, title, prompt, and model.
Course synthesis caches depend on source metadata, transcript-derived summaries,
prompt, schema, and model. Missing output files are recreated from valid caches
without another API request. Changed inputs are processed or summarized again.

## Discovery and Vimeo limitations

Discovery reads public Academy resource data without authentication and does not
follow links to other resources. It supports Plate `video`, `media_embed`, and
`iframe` nodes with a Vimeo URL. Missing embed titles are obtained from public
Vimeo oEmbed metadata; unsupported embeds or inaccessible metadata fail explicitly.
Existing discovery files are identified by their Academy URL path, including if
renamed. When using `discover`, an existing output requires confirmation to
overwrite; if confirmation is unavailable, the command fails.

The recorded `chatgpt-basics` resource has status `no_vimeo_embeds_found`.
`run` explicitly reports that no Vimeo videos were found and skips retrieval,
summarization, and synthesis; it makes no OpenAI API calls. This only describes
the resource content discovered, not other linked or older resources.

Retrieval depends on publicly accessible Vimeo player data and an English text
track. Some videos are private, unavailable, restricted, or have no exposed
English captions. Signed caption URLs expire and are resolved during retrieval;
they are not stored for later use. Captions can be AI-generated and contain
errors. No browser automation, access bypass, or third-party transcription
fallback is provided.

## Tests

Tests mock OpenAI transports and require no live API key:

```bash
python -m unittest discover -s tests -v
```
