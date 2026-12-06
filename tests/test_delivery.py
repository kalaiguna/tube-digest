"""T28-T30: Delivery agent Kroki + email dispatch."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import httpx

from agents.delivery import deliver
from schemas.summary import SynthesisResult


RESULT = SynthesisResult(
    tldr="Summary.",
    deep_dive="Deep dive prose.",
    visual_map="graph TD\nA --> B",
)
VIDEO_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


# T28 — Kroki succeeds → diagram_bytes passed to email
async def test_deliver_with_diagram(monkeypatch):
    monkeypatch.setenv("TO_EMAIL", "user@example.com")
    mock_email = AsyncMock(return_value="email_1")
    with patch("agents.delivery.render_diagram", AsyncMock(return_value=b"PNG")), \
         patch("agents.delivery.send_digest_email", mock_email):
        await deliver(RESULT, video_url=VIDEO_URL)
    _, kwargs = mock_email.call_args
    assert kwargs["diagram_bytes"] == b"PNG"


# T29 — Kroki raises → email sent with diagram_bytes=None
async def test_deliver_kroki_failure_sends_without_diagram(monkeypatch):
    monkeypatch.setenv("TO_EMAIL", "user@example.com")
    mock_email = AsyncMock(return_value="email_2")
    with patch("agents.delivery.render_diagram",
               AsyncMock(side_effect=httpx.HTTPStatusError(
                   "fail", request=MagicMock(), response=MagicMock()))), \
         patch("agents.delivery.send_digest_email", mock_email):
        await deliver(RESULT, video_url=VIDEO_URL)
    _, kwargs = mock_email.call_args
    assert kwargs["diagram_bytes"] is None


# T30 — missing TO_EMAIL raises KeyError before email send
async def test_deliver_missing_to_email_raises(monkeypatch):
    monkeypatch.delenv("TO_EMAIL", raising=False)
    with patch("agents.delivery.render_diagram", AsyncMock(return_value=b"PNG")):
        with pytest.raises(KeyError):
            await deliver(RESULT, video_url=VIDEO_URL)
