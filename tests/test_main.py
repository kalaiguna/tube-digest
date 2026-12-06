"""T31-T34: FastAPI webhook and health endpoint."""

import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient


SECRET = "test-secret"
VALID_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
VALID_PAYLOAD = {"message": {"text": VALID_URL}}


@pytest.fixture
def client(all_env_vars):
    from main import app
    with TestClient(app) as c:
        yield c


# T31 — wrong secret token → 403
def test_wrong_secret_token(client):
    response = client.post(
        "/telegram-webhook",
        json=VALID_PAYLOAD,
        headers={"x-telegram-bot-api-secret-token": "wrong-secret"},
    )
    assert response.status_code == 403


# T32 — valid URL + correct token → 200; run_workflow queued
def test_valid_url_queues_workflow(client):
    with patch("main.run_workflow", new_callable=AsyncMock) as mock_wf:
        response = client.post(
            "/telegram-webhook",
            json=VALID_PAYLOAD,
            headers={"x-telegram-bot-api-secret-token": SECRET},
        )
    assert response.status_code == 200
    assert response.json() == {"ok": True}
    mock_wf.assert_called_once_with(VALID_URL)


# T33 — plain text with no URL → 400
def test_no_url_in_message(client):
    response = client.post(
        "/telegram-webhook",
        json={"message": {"text": "just some text, no URL here"}},
        headers={"x-telegram-bot-api-secret-token": SECRET},
    )
    assert response.status_code == 400


# T34 — GET /health → 200 {"status": "ok"}
def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
