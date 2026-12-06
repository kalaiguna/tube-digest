"""T15-T17: Kroki Mermaid → PNG rendering."""

import pytest
import httpx
from unittest.mock import AsyncMock, MagicMock, patch

from tools.kroki import render_diagram


def _mock_client(content: bytes = b"PNG", status_code: int = 200):
    response = MagicMock()
    response.content = content
    response.raise_for_status = MagicMock()
    if status_code >= 400:
        response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=MagicMock(status_code=status_code)
        )
    client = AsyncMock()
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=False)
    client.post = AsyncMock(return_value=response)
    return client


# T15 — POST body is raw Mermaid string with correct Content-Type
async def test_render_diagram_post_content_type():
    mermaid = "graph TD\nA --> B"
    mock_client = _mock_client()
    with patch("tools.kroki.httpx.AsyncClient", return_value=mock_client):
        await render_diagram(mermaid)
    _, kwargs = mock_client.post.call_args
    assert kwargs["content"] == mermaid.encode("utf-8")
    assert "text/plain" in kwargs["headers"]["Content-Type"]


# T16 — 200 response returns PNG bytes
async def test_render_diagram_returns_png_bytes():
    mock_client = _mock_client(content=b"\x89PNG\r\n")
    with patch("tools.kroki.httpx.AsyncClient", return_value=mock_client):
        result = await render_diagram("graph TD\nA --> B")
    assert result == b"\x89PNG\r\n"


# T17 — 4xx raises HTTPStatusError
async def test_render_diagram_4xx_raises():
    mock_client = _mock_client(status_code=400)
    with patch("tools.kroki.httpx.AsyncClient", return_value=mock_client):
        with pytest.raises(httpx.HTTPStatusError):
            await render_diagram("invalid mermaid")
