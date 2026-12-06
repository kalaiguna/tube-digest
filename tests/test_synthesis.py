"""T25-T27: Synthesis agent two-pass Gemini calls."""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from agents.synthesis import synthesize
from schemas.summary import SynthesisResult


FLASH_JSON = json.dumps({
    "tldr": "A concise summary.",
    "deep_dive": "Flash draft prose.",
    "visual_map": "graph TD\nA --> B",
})


def _make_flash_response(text: str | None):
    resp = MagicMock()
    resp.text = text
    resp.candidates = [MagicMock(finish_reason="SAFETY" if text is None else "STOP")]
    return resp


def _make_pro_response(text: str):
    resp = MagicMock()
    resp.text = text
    return resp


def _mock_client(flash_response, pro_response=None, pro_raises=None):
    mock_models = AsyncMock()
    if pro_raises:
        mock_models.generate_content = AsyncMock(
            side_effect=[flash_response, pro_raises]
        )
    else:
        mock_models.generate_content = AsyncMock(
            side_effect=[flash_response, pro_response]
        )
    client = MagicMock()
    client.aio.models = mock_models
    return client


# T25 — empty Flash response raises RuntimeError
async def test_synthesize_empty_flash_raises():
    client = _mock_client(_make_flash_response(None))
    with patch("agents.synthesis._get_client", return_value=client):
        with pytest.raises(RuntimeError, match="Flash model returned an empty response"):
            await synthesize("some transcript")


# T26 — Pro failure retains Flash deep_dive
async def test_synthesize_pro_failure_retains_flash_deep_dive():
    flash = _make_flash_response(FLASH_JSON)
    client = _mock_client(flash, pro_raises=RuntimeError("Pro API down"))
    with patch("agents.synthesis._get_client", return_value=client):
        result = await synthesize("some transcript")
    assert isinstance(result, SynthesisResult)
    assert result.deep_dive == "Flash draft prose."


# T27 — both passes succeed; Pro deep_dive used
async def test_synthesize_both_passes_succeed():
    flash = _make_flash_response(FLASH_JSON)
    pro = _make_pro_response("High-quality Pro prose.")
    client = _mock_client(flash, pro_response=pro)
    with patch("agents.synthesis._get_client", return_value=client):
        result = await synthesize("some transcript")
    assert result.deep_dive == "High-quality Pro prose."
    assert result.tldr == "A concise summary."
    assert result.visual_map == "graph TD\nA --> B"
