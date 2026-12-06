"""FastAPI entry point — Telegram webhook + health check."""

import logging
import os
import re
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from workflow import run_workflow

logger = logging.getLogger(__name__)

_REQUIRED_ENV_VARS = [
    "TELEGRAM_WEBHOOK_SECRET",
    "GOOGLE_API_KEY",
    "DEEPGRAM_API_KEY",
    "RESEND_API_KEY",
    "TO_EMAIL",
]

# Matches http(s):// URLs — intentionally permissive; workflow validates YouTube-ness.
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)


@asynccontextmanager
async def _lifespan(app: FastAPI):
    missing = [v for v in _REQUIRED_ENV_VARS if not os.environ.get(v)]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")
    logger.info("tube-digest startup OK — all required env vars present")
    yield


app = FastAPI(title="tube-digest", lifespan=_lifespan)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/telegram-webhook")
async def telegram_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
):
    if x_telegram_bot_api_secret_token != os.environ.get("TELEGRAM_WEBHOOK_SECRET"):
        raise HTTPException(status_code=403)

    payload = await request.json()

    text: str = (payload.get("message") or {}).get("text") or ""
    text = text.strip()

    match = _URL_RE.search(text)
    if not match:
        raise HTTPException(status_code=400, detail="No URL found in message text")

    url = match.group(0)
    logger.info("queuing workflow for url=%s", url)
    background_tasks.add_task(_run_workflow_logged, url)

    return JSONResponse({"ok": True})


async def _run_workflow_logged(url: str) -> None:
    try:
        await run_workflow(url)
    except Exception as exc:
        logger.error("workflow failed for url=%s: %s", url, exc, exc_info=True)
