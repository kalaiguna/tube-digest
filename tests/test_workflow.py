"""T35-T37: Pipeline orchestrator."""

import pytest
from unittest.mock import AsyncMock, patch

from workflow import run_workflow
from schemas.summary import SynthesisResult


RESULT = SynthesisResult(
    tldr="Summary.",
    deep_dive="Prose.",
    visual_map="graph TD\nA --> B",
)
VIDEO_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


# T35 — all stages succeed; deliver called with SynthesisResult
async def test_workflow_all_stages_succeed():
    mock_deliver = AsyncMock(return_value="email_ok")
    with patch("workflow.ingest", AsyncMock(return_value=("vid123", "transcript"))), \
         patch("workflow.synthesize", AsyncMock(return_value=RESULT)), \
         patch("workflow.deliver", mock_deliver):
        await run_workflow(VIDEO_URL)
    mock_deliver.assert_called_once_with(RESULT, video_url=VIDEO_URL)


# T36 — ingest raises; exception propagates
async def test_workflow_ingest_raises():
    with patch("workflow.ingest", AsyncMock(side_effect=RuntimeError("ingest failed"))), \
         patch("workflow.synthesize", AsyncMock()), \
         patch("workflow.deliver", AsyncMock()):
        with pytest.raises(RuntimeError, match="ingest failed"):
            await run_workflow(VIDEO_URL)


# T37 — synthesize raises; exception propagates
async def test_workflow_synthesize_raises():
    with patch("workflow.ingest", AsyncMock(return_value=("vid123", "transcript"))), \
         patch("workflow.synthesize", AsyncMock(side_effect=RuntimeError("synthesis failed"))), \
         patch("workflow.deliver", AsyncMock()):
        with pytest.raises(RuntimeError, match="synthesis failed"):
            await run_workflow(VIDEO_URL)
