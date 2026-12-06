# tube-digest — Backlog & Roadmap

---

## Milestone map

| Version | Theme | Status |
|---|---|---|
| v0.1.0 | Scaffolding — `requirements.txt`, Dockerfile, directory structure | ✅ Done |
| v0.2.0 | Core tools — transcript, Deepgram stream, Kroki, Resend, Pydantic schema | ✅ Done |
| v0.3.0 | Agents & workflow — ADK ingestion → synthesis → delivery pipeline | ✅ Done |
| v1.0.0 | Entry point — FastAPI webhook, BackgroundTasks, health endpoint | ✅ Done |
| v1.1.0 | Unit tests — pytest suite covering tools, schema, agents, and main | 🔜 Next |
| v1.2.0 | Quality gate — Flash-based content filter before full pipeline runs | Candidate |
| v1.3.0 | Reliability — retry logic, error Telegram replies, structured logging | Candidate |
| v1.4.0 | Multi-user — per-user email config stored in Firestore / env map | Candidate |
| v1.5.0 | Email enhancements — 5 key takeaways tier + HTML concept map fallback | Candidate |
| v2.0.0 | Playlist support — batch-digest a YouTube playlist into one email | Future |
| v2.1.0 | Notion export — push digest blocks into a Notion page via API | Future |
| v2.2.0 | Video Q&A — conversational follow-up about the video via Telegram | Future |
| v2.3.0 | Gemini native video path — bypass transcript via `file_data` + `mediaResolution` | Future |
| v3.0.0 | Web companion — dashboard showing digest history from Firestore | Future |

---

## v0.1.0 — Scaffolding ✅

- `requirements.txt` with pinned versions
- `Dockerfile` — multi-stage, non-root user, Cloud Run `$PORT`
- `.dockerignore`
- Full directory structure: `agents/`, `tools/`, `schemas/`, `templates/`
- Empty `__init__.py` stubs for all packages
- Phase 3/4 stub files (`main.py`, `workflow.py`, agent files)
- Project-level files: `README.md`, `CHANGELOG.md`, `LICENSE`, `.gitignore`
- `docs/` structure: `spec.md`, `guide.md`, `implementation-plan.md`, `backlog.md`

---

## v0.2.0 — Core Tools ✅

- `schemas/summary.py` — `SynthesisResult` with `@field_validator` stripping Mermaid
  code fences
- `tools/transcript.py` — YouTube transcript extraction; handles all URL formats;
  runs sync library in thread executor; strips `[Music]` noise
- `tools/deepgram_stream.py` — `yt-dlp -o -` → async generator → Deepgram HTTP POST;
  zero disk I/O; zero ffmpeg; 64 KiB chunked reads
- `tools/kroki.py` — Mermaid → PNG via Kroki HTTP POST (no base64/zlib GET)
- `tools/resend_email.py` — Jinja2 render + base64 diagram embedding + Resend SDK
- `templates/email.html` — responsive HTML email with TL;DR card, deep-dive section,
  diagram block, and footer

---

## v0.3.0 — Agents & Workflow ✅

- `agents/ingestion.py` — transcript → Deepgram fallback chain; re-uses `_extract_video_id` on the fallback path
- `agents/synthesis.py` — Flash pass with `response_schema=_TierOneOutput`; Pro pass overrides `deep_dive`; Flash draft retained as fallback if Pro fails
- `agents/delivery.py` — Kroki non-fatal (email sent without diagram on failure); `TO_EMAIL` injected from env
- `workflow.py` — `run_workflow(video_url)` sequential pipeline; exceptions logged and re-raised for BackgroundTask visibility

See [implementation-plan.md — Phase 3](implementation-plan.md#phase-3--agents--workflow)
for file-level notes.

---

## v1.0.0 — Entry Point ✅

- `main.py` — FastAPI `/telegram-webhook` with `BackgroundTasks`
- `X-Telegram-Bot-Api-Secret-Token` validation (403 on mismatch)
- URL extracted from `message.text` via regex; 400 when no URL present
- Background task wrapper logs workflow exceptions without crashing the process
- `/health` endpoint for Cloud Run probes
- Startup env-var validation — raises `RuntimeError` on missing vars before accepting traffic

See [implementation-plan.md — Phase 4](implementation-plan.md#phase-4--entry-point)
for file-level notes.

---

## v1.1.0 — Unit Tests (Candidate)

**Scope:** pytest suite with no real API calls — all external services mocked.

| Module | Test cases |
|---|---|
| `schemas/summary.py` | Validator strips ` ```mermaid…``` `, plain ` ``` `, and passes through clean code |
| `tools/transcript.py` | `_extract_video_id` for all URL formats (watch, youtu.be, shorts, embed); `NoTranscriptFound` propagates |
| `tools/deepgram_stream.py` | Async generator yields chunks and reaps subprocess on EOF; response JSON parsed correctly; malformed response raises `RuntimeError` |
| `tools/kroki.py` | POST body is raw Mermaid string; `raise_for_status` triggers on 4xx |
| `tools/resend_email.py` | Base64 data URI generated correctly; Jinja2 renders without diagram when `diagram_bytes=None` |
| `agents/ingestion.py` | Caption path returns `(video_id, text)`; fallback triggered on `TranscriptsDisabled` and `NoTranscriptFound` |
| `agents/synthesis.py` | Empty Flash response raises `RuntimeError`; Pro failure retains Flash `deep_dive` |
| `agents/delivery.py` | Kroki failure → email sent without diagram; `TO_EMAIL` read from env |
| `main.py` | Wrong secret token → 403; valid URL → 200 + task queued; missing `message.text` → 400 |
| `workflow.py` | Full pipeline with all tools mocked; exception in any stage propagates |

**Setup:** `pytest` + `pytest-asyncio` (`asyncio_mode = auto`). Add `pytest.ini` and `tests/` directory.

---

## v1.2.0 — Content Quality Gate (Candidate)

A lightweight Gemini Flash pre-check that runs before the full pipeline. If the video
is clickbait, AI slop, or information-poor, the pipeline exits immediately and notifies
the user — spending ~$0.0002 instead of ~$0.20+.

**Cost case:**

| Scenario | Cost |
|---|---|
| Gate rejects video | ~$0.0002 (Flash only) |
| Gate passes, captions exist | ~$0.02–0.05 (+ Flash gate) |
| Gate passes, no captions | ~$0.20–0.25 (+ Flash gate) |

**Pipeline position** — inserted between ingestion and synthesis:

```
ingest() → quality_gate() → synthesize() → deliver()
                │ reject
                ▼
        Telegram: 🛑 Skipped — [reason]
```

**Three evaluation pillars:**

| Pillar | What it detects |
|---|---|
| Title/Content Divergence | Sensationalist title; video body never delivers the claim |
| Information Density (SNR) | Excessive filler, sponsor padding, same point repeated to stretch runtime |
| AI Slop | Synthetic voiceover scripts; surface-level Wikipedia regurgitation; zero original insight |

**New files required:**

- `schemas/quality.py` — `ContentQualityAssessment(is_valuable, quality_score, primary_category, rejection_reason)`
- `tools/metadata.py` — `yt-dlp --dump-json` to fetch `title`, `duration`, `description`, `channel` (required for Title/Content Divergence pillar — not currently in the pipeline)
- `agents/quality_gate.py` — Flash call with `response_schema=ContentQualityAssessment`; samples first 2,000 words of transcript

**Configuration:**

- `QUALITY_THRESHOLD` env var (default `0.6`) — score below this triggers rejection; tunable without redeploy

**Telegram rejection message** (requires Phase 4 `chat_id` threading):

```
🛑 Content Filter Triggered
Title: {video_title}
Score: {quality_score:.2f}/1.00 ({primary_category})
Reason: {rejection_reason}

Pipeline halted — kept your digest clean.
```

**Dependencies:** v1.0.0 (Phase 4) must be complete for the Telegram rejection reply.
The gate logic itself (`quality_gate.py`) can be built and unit-tested independently.

---

## v1.3.0 — Reliability (Candidate)

- Retry with exponential backoff for Kroki and Deepgram calls
- Send a Telegram error message to the user when the pipeline fails (instead of silent
  failure)
- Structured JSON logging for Cloud Logging compatibility
- `PIPELINE_TIMEOUT_SECONDS` env var to cap runaway long videos

---

## v1.4.0 — Multi-user (Candidate)

**Problem:** `TO_EMAIL` is a single static env var — every Telegram user sends their
digest to the same address.

**Solution:**
- Store `{telegram_user_id: email_address}` in Firestore (or a JSON env var for small
  deploys)
- Webhook handler looks up the sender's user ID and routes the email accordingly
- Fall back to `TO_EMAIL` if no mapping exists (single-user mode preserved)

---

## v1.5.0 — Email Enhancements (Candidate)

### 5 Key Takeaways

Add a "5 Key Takeaways" numbered list as a distinct output tier in the digest email,
positioned between the TL;DR card and the Deep Dive section.

**Changes required:**

- `schemas/summary.py` — add `takeaways: list[str]` field to `SynthesisResult` with
  a validator enforcing `len == 5`
- `agents/synthesis.py` — extend `_FLASH_PROMPT` and `_TierOneOutput` to produce
  exactly 5 takeaway strings alongside `tldr` / `deep_dive` / `visual_map`
- `templates/email.html` — add a `<ol>` block rendering `{{ takeaways }}`

**Prompt guidance (from tube-digest-spa):** each takeaway should be a plain-language
phrase of about 6–14 words, concrete rather than abstract, written the way a person
would say it aloud; no trailing period; avoid filler; do not repeat the tldr.

**Value:** a reader spending 20 seconds on the email can extract concrete value
before deciding whether to read the full Deep Dive.

### HTML Concept Map Fallback

Render concepts as a pure HTML tree using Jinja2 loops instead of (or as a fallback
to) the Mermaid PNG from Kroki.

**Motivation:** Kroki is a non-fatal external dependency — if it fails, the email
currently arrives without any visual map. An HTML tree rendered server-side always
works: no external HTTP call, no base64 embedding, no outage risk.

**Changes required:**

- `templates/email.html` — add a Jinja2-templated `<div>` tree block that renders
  when `diagram_bytes` is `None`
- `tools/resend_email.py` — pass the raw `visual_map` string to the template so the
  Jinja2 fallback can parse and render the concept nodes

**Reference CSS (from tube-digest-spa):** `.concept-root` (highlighted root node) +
`.concept-branches > li` (branch cards) + `::before` pseudo-elements for the
connector lines — no external dependencies.

**Note:** Mermaid → PNG via Kroki remains the primary path; the HTML tree is the
fallback, not a replacement.

---

## v2.0.0 — Playlist Support (Future)

Accept a YouTube playlist URL and send one combined email with a digest per video,
ordered chronologically. Cap at configurable `MAX_PLAYLIST_VIDEOS`.

---

## v2.1.0 — Notion Export (Future)

After synthesising, push the TL;DR, deep-dive, and diagram to a Notion page via the
Notion API. Useful for building a personal knowledge base from watched videos.

---

## v2.2.0 — Video Q&A via Telegram (Future)

After receiving the digest email, the user can send follow-up questions about the
video directly in the same Telegram chat. The bot answers conversationally, grounded
in the transcript of that specific video.

**User flow:**
1. User sends a YouTube URL → digest email arrives as today.
2. User replies in Telegram: *"What did he say about attention mechanisms?"*
3. Bot answers based on the video's content, remembering previous questions in the
   same session.
4. User sends `/done` to end the Q&A session.

**Why ADK becomes justified here:**
This is the first feature that requires stateful multi-turn conversation. The
transcript must be held in context across messages, and the agent must remember what
was already asked. `LlmAgent` + `Runner` + `InMemorySessionService` from `google-adk`
is the natural fit — exactly the pattern used in deutsch-adk-coach.

**Technical outline:**
- Store the transcript in Firestore keyed by `(telegram_user_id, video_id)` after
  ingestion — needed for the bot to recall it when a follow-up arrives later.
- `VideoQAAgent` — `LlmAgent` with the transcript injected into the system prompt;
  `read_transcript` tool fetches it from Firestore.
- `workflow.py` extended: after delivery, save transcript to Firestore.
- `main.py` extended: detect if the incoming message is a follow-up (no URL detected)
  and route to `VideoQAAgent` instead of `run_workflow`.
- Per-user `asyncio.Lock` to serialise rapid messages (same pattern as deutsch-adk-coach).

**Prerequisites:** v1.3.0 (multi-user) so each user's transcript is stored separately.

---

## v2.3.0 — Gemini Native Video Path (Future)

Bypass transcript fetching entirely by passing the YouTube URL directly to Gemini as
a `file_data` part with `mediaResolution: "MEDIA_RESOLUTION_LOW"`.

**Motivation:** Gemini's native video understanding eliminates the
`youtube-transcript-api` → Deepgram fallback chain for supported videos, reducing
latency and cost on the ingestion path.

**Pipeline position** — new fast path before the existing caption check:

```
Gemini native video → (if unsupported/private) caption API → (if no captions) Deepgram
```

**Changes required:**

- `agents/ingestion.py` — add a first-pass attempt using `google-genai`
  `file_data` part; fall back to existing `get_transcript` → `transcribe_audio` chain
  on `400` or video-unavailable errors
- `synthesis.py` — `_FLASH_PROMPT` and `_PRO_PROMPT` accept either a transcript
  string or a raw `file_data` part; the native path skips the separate transcript text

**Prerequisite:** Verify Gemini model support for YouTube URLs and
`mediaResolution` parameter availability in the `google-genai` SDK version in use.

---

## v3.0.0 — Web Companion (Future)

A Firestore-backed web dashboard showing:
- Recent digests (title, TL;DR preview, date)
- Visual map thumbnails
- Full deep-dive view per video

---

## Dev tooling (not versioned)

### Google Cloud MCP (candidate)

`gcloud-mcp` (`googleapis/gcloud-mcp`) in Claude Code sessions would allow inspecting
Cloud Run logs, env vars, and Cloud Scheduler jobs without leaving the editor. No app
code changes required — this is a dev workflow improvement only.

### ADK dev UI

`adk web` (ships with `google-adk`) provides a local browser UI for inspecting agent
runs and tool call events. Useful for debugging synthesis prompts without triggering
the full Telegram → email pipeline.

### `part.thought` guard in synthesis (model upgrade note)

When upgrading to Gemini 2.5 Flash or Pro with thinking enabled, the response
`candidates[0].content.parts` array includes `{thought: True, text: "..."}` chunks
before the final answer. The current `synthesis.py` calls `flash_response.text`
which the SDK resolves correctly, but if switching to manual parts iteration (e.g.
for streaming), add an explicit guard: `if not part.thought`.

No code change needed today; add the guard at the point of model upgrade.

### Markdown escaper reference (future export feature)

tube-digest-spa ships a production-tested `markdownText()` function that correctly
escapes `\ \` ` * _ [] <> |` and leading syntax characters (`#`, `+-`, `\d.`) for
safe Markdown output. Use as the reference implementation when adding Markdown export
to Notion (v2.1.0) or any future `/export` Telegram command.

---

## Out of scope

- Storing transcripts or summaries in Firestore (v1.x is stateless)
- Support for non-YouTube video URLs (Vimeo, Loom, etc.)
- On-device/local model inference
