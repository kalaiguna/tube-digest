"""Shared fixtures for the tube-digest test suite."""

import pytest


SAMPLE_TRANSCRIPT = (
    "Welcome to this video about machine learning. Today we will cover neural networks, "
    "gradient descent, and backpropagation. Neural networks are inspired by the brain. "
    "Gradient descent finds the minimum of a loss function. Backpropagation computes "
    "gradients efficiently. These three ideas form the foundation of modern deep learning."
)

SAMPLE_SYNTHESIS = {
    "tldr": "Neural networks, gradient descent, and backpropagation form the core of deep learning.",
    "deep_dive": "Deep learning is built on three interrelated ideas...",
    "visual_map": "graph TD\n    A[Neural Networks] --> B[Gradient Descent]\n    B --> C[Backpropagation]",
}

FAKE_EMAIL_ID = "email_abc123"
FAKE_VIDEO_ID = "dQw4w9WgXcQ"


@pytest.fixture
def all_env_vars(monkeypatch):
    """Set all required env vars."""
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "test-secret")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")
    monkeypatch.setenv("DEEPGRAM_API_KEY", "test-deepgram-key")
    monkeypatch.setenv("RESEND_API_KEY", "test-resend-key")
    monkeypatch.setenv("TO_EMAIL", "test@example.com")
