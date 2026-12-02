# openai-tutorial-summary-automation

## Phase 1 proof of concept

The first Vimeo transcript retrieval probe is implemented in `main.py`.

Run it with:

```bash
python main.py --video-id 1030188354 --output-dir transcripts/original
```

The script:

1. Downloads the public Vimeo video page.
2. Extracts the player hash and loads the Vimeo player configuration.
3. Finds public text tracks.
4. Downloads the English track as VTT.
5. Saves the VTT and retrieval metadata.

### Confirmed Vimeo behavior

- The public page is reachable.
- The player configuration exposes a public `text_tracks` array.
- The known video exposes English and several translated auto-generated tracks.
- The English track is accessible through `captions.vimeo.com` as a signed VTT URL.
- The signed track URL has an expiration, so it should be resolved and downloaded during each retrieval rather than stored as a permanent URL.
- VTT timestamps and caption provenance are available.

## Phase 2: transcript processing

The transcript processor in `modules/transcript_processor.py` accepts VTT, SRT, or plain text.

Run it against the retrieved proof-of-concept transcript:

```bash
python -m modules.transcript_processor transcripts/original/1030188354.vtt --output-dir transcripts/cleaned
```

The processor:

- Removes VTT/SRT numbering, timing markup, and HTML tags.
- Preserves timestamps and optional speaker labels.
- Removes exact and overlapping duplicate cues.
- Builds readable timestamped paragraphs.
- Writes cleaned text and structured JSON under `transcripts/cleaned/`.

## Module D: video summarization

The summarizer in `modules/summarizer.py` sends a cleaned transcript to the OpenAI Responses API and produces:

- An executive summary.
- A detailed timestamped topic summary.
- Key learning points.
- Practical applications.
- Important terminology.
- Actual prompts and examples versus suggested prompts.
- A timestamped outline.

Add your API key to the repository `.env` file:

```dotenv
OPENAI_API_KEY=your-api-key-here
```

The `.env` file is ignored by Git. Then run the summarizer directly:

```bash
python -m modules.summarizer transcripts/cleaned/1030188354.json --video-title "Introduction to Prompt Engineering"
```

Outputs are written to `summaries/videos/` as Markdown and JSON. Completed summaries are cached by transcript, model, and prompt so repeated runs do not call the API again.

### Authentication and limitations

- This proof currently confirms the English public caption resource; no Vimeo account or API token was required.
- Vimeo's official API may provide text-track access for owned or authorized videos, but that was not required for this public sample.
- The available captions are AI-generated, so wording and segmentation may contain transcription errors.
- Some videos may expose no public text tracks and should require browser automation or an authorized transcription fallback.

