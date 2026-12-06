"""T05-T10: _extract_video_id URL parsing and get_transcript."""

import pytest
from unittest.mock import MagicMock, patch
from youtube_transcript_api import NoTranscriptFound

from tools.transcript import _extract_video_id, get_transcript


def _snippet(text: str):
    """Return a mock FetchedTranscriptSnippet with a .text attribute."""
    s = MagicMock()
    s.text = text
    return s


# T05
def test_extract_watch_url():
    assert _extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"


# T06
def test_extract_youtu_be():
    assert _extract_video_id("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ"


# T07
def test_extract_shorts():
    assert _extract_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ") == "dQw4w9WgXcQ"


# T08
def test_extract_embed():
    assert _extract_video_id("https://www.youtube.com/embed/dQw4w9WgXcQ") == "dQw4w9WgXcQ"


# T09 — unrecognised URL
def test_extract_unrecognised_raises():
    with pytest.raises(ValueError):
        _extract_video_id("https://vimeo.com/123456")


# T09b — lookalike host rejected
def test_extract_lookalike_host_raises():
    with pytest.raises(ValueError):
        _extract_video_id("https://youtube.com.evil.com/watch?v=abc1234567x")


# T09c — duplicate v= params rejected
def test_extract_duplicate_v_raises():
    with pytest.raises(ValueError):
        _extract_video_id("https://www.youtube.com/watch?v=abc1234567x&v=xyz1234567x")


# T10a — success path: .text attribute access on FetchedTranscriptSnippet
async def test_get_transcript_success():
    snippets = [_snippet("Hello world"), _snippet("[Music]"), _snippet("How are you")]
    with patch("tools.transcript.YouTubeTranscriptApi") as MockApi:
        MockApi.return_value.fetch.return_value = snippets
        video_id, text = await get_transcript("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    assert video_id == "dQw4w9WgXcQ"
    assert "Hello world" in text
    assert "How are you" in text
    assert "[Music]" not in text  # noise stripped


# T10b — NoTranscriptFound propagates
async def test_get_transcript_propagates_no_transcript():
    with patch("tools.transcript.YouTubeTranscriptApi") as MockApi:
        MockApi.return_value.fetch.side_effect = NoTranscriptFound("dQw4w9WgXcQ", [], MagicMock())
        with pytest.raises(NoTranscriptFound):
            await get_transcript("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
