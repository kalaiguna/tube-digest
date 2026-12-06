"""T11-T14: yt-dlp audio stream and Deepgram transcription."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from tools.deepgram_stream import _yt_dlp_audio_stream, transcribe_audio


def _mock_process(chunks: list[bytes]):
    process = MagicMock()
    process.stdout = AsyncMock()
    process.stdout.read = AsyncMock(side_effect=chunks + [b""])
    process.stdout.feed_eof = MagicMock()
    process.wait = AsyncMock()
    return process


def _mock_httpx_client(json_body: dict, status_code: int = 200):
    response = MagicMock()
    response.raise_for_status = MagicMock()
    response.json = MagicMock(return_value=json_body)
    if status_code >= 400:
        import httpx
        response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=MagicMock(status_code=status_code)
        )
    client = AsyncMock()
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=False)
    client.post = AsyncMock(return_value=response)
    return client


# T11 — async generator yields chunks and reaps process
async def test_yt_dlp_audio_stream_yields_and_reaps():
    process = _mock_process([b"chunk1", b"chunk2"])
    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=process)):
        chunks = []
        async for chunk in _yt_dlp_audio_stream("https://www.youtube.com/watch?v=abc"):
            chunks.append(chunk)
    assert chunks == [b"chunk1", b"chunk2"]
    process.wait.assert_called_once()


# T12 — valid Deepgram JSON returns transcript
async def test_transcribe_audio_valid_response(monkeypatch):
    monkeypatch.setenv("DEEPGRAM_API_KEY", "test-key")
    deepgram_json = {
        "results": {
            "channels": [{"alternatives": [{"transcript": "hello world"}]}]
        }
    }
    process = _mock_process([b"audio"])
    mock_client = _mock_httpx_client(deepgram_json)
    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=process)), \
         patch("tools.deepgram_stream.httpx.AsyncClient", return_value=mock_client):
        result = await transcribe_audio("https://www.youtube.com/watch?v=abc")
    assert result == "hello world"


# T13 — malformed Deepgram response raises RuntimeError
async def test_transcribe_audio_malformed_response(monkeypatch):
    monkeypatch.setenv("DEEPGRAM_API_KEY", "test-key")
    process = _mock_process([b"audio"])
    mock_client = _mock_httpx_client({"unexpected": "shape"})
    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=process)), \
         patch("tools.deepgram_stream.httpx.AsyncClient", return_value=mock_client):
        with pytest.raises(RuntimeError, match="Unexpected Deepgram response shape"):
            await transcribe_audio("https://www.youtube.com/watch?v=abc")


# T14 — HTTP 4xx from Deepgram raises
async def test_transcribe_audio_http_error(monkeypatch):
    monkeypatch.setenv("DEEPGRAM_API_KEY", "test-key")
    import httpx
    process = _mock_process([b"audio"])
    mock_client = _mock_httpx_client({}, status_code=401)
    with patch("asyncio.create_subprocess_exec", AsyncMock(return_value=process)), \
         patch("tools.deepgram_stream.httpx.AsyncClient", return_value=mock_client):
        with pytest.raises(httpx.HTTPStatusError):
            await transcribe_audio("https://www.youtube.com/watch?v=abc")
