"""T18-T21: Resend email rendering and dispatch."""

import base64
import pytest
from unittest.mock import MagicMock, patch

from tools.resend_email import _diagram_data_uri, send_digest_email


# T18 — data URI format
def test_diagram_data_uri():
    png = b"\x89PNG\r\nfakedata"
    uri = _diagram_data_uri(png)
    assert uri.startswith("data:image/png;base64,")
    decoded = base64.b64decode(uri.split(",", 1)[1])
    assert decoded == png


# T19 — email HTML contains data URI when diagram provided
async def test_send_digest_email_with_diagram(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "test-key")
    captured = {}
    def fake_send(params):
        captured["html"] = params["html"]
        return {"id": "email_123"}
    with patch("tools.resend_email.resend.Emails.send", side_effect=fake_send):
        email_id = await send_digest_email(
            to="user@example.com",
            video_url="https://www.youtube.com/watch?v=abc",
            video_title="Test Video",
            tldr="Short summary.",
            deep_dive="Long prose.",
            diagram_bytes=b"PNG",
        )
    assert email_id == "email_123"
    assert "data:image/png;base64," in captured["html"]


# T20 — email renders without diagram block when diagram_bytes is None
async def test_send_digest_email_without_diagram(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "test-key")
    captured = {}
    def fake_send(params):
        captured["html"] = params["html"]
        return {"id": "email_456"}
    with patch("tools.resend_email.resend.Emails.send", side_effect=fake_send):
        email_id = await send_digest_email(
            to="user@example.com",
            video_url="https://www.youtube.com/watch?v=abc",
            video_title=None,
            tldr="Short summary.",
            deep_dive="Long prose.",
            diagram_bytes=None,
        )
    assert email_id == "email_456"
    assert "data:image/png;base64," not in captured["html"]


# T21 — Resend mock id is returned
async def test_send_digest_email_returns_id(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "test-key")
    with patch("tools.resend_email.resend.Emails.send", return_value={"id": "resend_xyz"}):
        email_id = await send_digest_email(
            to="user@example.com",
            video_url="https://www.youtube.com/watch?v=abc",
            video_title="Title",
            tldr="TL;DR",
            deep_dive="Deep dive.",
        )
    assert email_id == "resend_xyz"
