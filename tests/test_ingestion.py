"""T22-T24: Ingestion agent transcript/fallback paths."""

import pytest
from unittest.mock import AsyncMock, patch
from youtube_transcript_api import NoTranscriptFound, TranscriptsDisabled

from agents.ingestion import ingest


VIDEO_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


# T22 — caption path returns (video_id, text)
async def test_ingest_caption_path():
    with patch("agents.ingestion.get_transcript",
               AsyncMock(return_value=("dQw4w9WgXcQ", "transcript text"))):
        video_id, text = await ingest(VIDEO_URL)
    assert video_id == "dQw4w9WgXcQ"
    assert text == "transcript text"


# T23 — TranscriptsDisabled triggers audio fallback
async def test_ingest_fallback_on_transcripts_disabled():
    mock_transcribe = AsyncMock(return_value="audio transcript")
    with patch("agents.ingestion.get_transcript",
               AsyncMock(side_effect=TranscriptsDisabled("dQw4w9WgXcQ"))), \
         patch("agents.ingestion.transcribe_audio", mock_transcribe):
        video_id, text = await ingest(VIDEO_URL)
    mock_transcribe.assert_called_once_with(VIDEO_URL)
    assert text == "audio transcript"


# T24 — NoTranscriptFound triggers audio fallback
async def test_ingest_fallback_on_no_transcript_found():
    from unittest.mock import MagicMock
    mock_transcribe = AsyncMock(return_value="audio transcript")
    with patch("agents.ingestion.get_transcript",
               AsyncMock(side_effect=NoTranscriptFound("dQw4w9WgXcQ", [], MagicMock()))), \
         patch("agents.ingestion.transcribe_audio", mock_transcribe):
        video_id, text = await ingest(VIDEO_URL)
    mock_transcribe.assert_called_once_with(VIDEO_URL)
    assert video_id == "dQw4w9WgXcQ"
