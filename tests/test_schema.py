"""T01-T04: SynthesisResult.visual_map field validator."""

import pytest
from schemas.summary import SynthesisResult


def _make(**kwargs):
    defaults = dict(tldr="A summary.", deep_dive="Some prose.", visual_map="graph TD\nA --> B")
    return SynthesisResult(**{**defaults, **kwargs})


# T01
def test_strips_mermaid_code_fence():
    result = _make(visual_map="```mermaid\ngraph TD\nA --> B\n```")
    assert result.visual_map == "graph TD\nA --> B"


# T02
def test_strips_plain_code_fence():
    result = _make(visual_map="```\ngraph TD\nA --> B\n```")
    assert result.visual_map == "graph TD\nA --> B"


# T03
def test_passthrough_clean_code():
    raw = "graph TD\nA --> B"
    result = _make(visual_map=raw)
    assert result.visual_map == raw


# T04
def test_non_string_passthrough():
    with pytest.raises(Exception):
        _make(visual_map=123)
