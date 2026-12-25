from types import SimpleNamespace

import httpx
import pytest

from scheduler import N8NClient, WorkflowError


class FakeResponse:
    def __init__(self, status_code, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text or ("" if payload is None else str(payload))

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


def make_client():
    settings = SimpleNamespace(
        n8n_base_url="https://n8n.example",
        webhook_auth_secret="secret",
        dry_run=True,
        operating_mode="recommendation_only",
        ai_provider="gemini",
    )
    return N8NClient(settings)


def test_trigger_retries_until_webhook_is_registered(monkeypatch):
    responses = [
        FakeResponse(404, text="Cannot POST /webhook/gmail-email-intelligence"),
        FakeResponse(404, text="Cannot POST /webhook/gmail-email-intelligence"),
        FakeResponse(200, payload={"status": "accepted"}),
    ]
    calls = {"count": 0}

    def fake_post(*args, **kwargs):
        calls["count"] += 1
        return responses.pop(0)

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr("scheduler.time.sleep", lambda seconds: None)

    result = make_client().trigger("intelligence", "exec-1", ready_timeout_seconds=30, interval=0)
    assert result == {"status": "accepted"}
    assert calls["count"] == 3


def test_trigger_does_not_retry_auth_failures(monkeypatch):
    def fake_post(*args, **kwargs):
        return FakeResponse(401, text="unauthorized")

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr("scheduler.time.sleep", lambda seconds: None)

    with pytest.raises(WorkflowError, match="HTTP 401"):
        make_client().trigger("intelligence", "exec-1", ready_timeout_seconds=30, interval=0)


def test_trigger_times_out_if_webhook_never_registers(monkeypatch):
    def fake_post(*args, **kwargs):
        return FakeResponse(404, text="Cannot POST /webhook/gmail-email-intelligence")

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr("scheduler.time.sleep", lambda seconds: None)
    monkeypatch.setattr("scheduler.time.time", lambda: 100.0)

    with pytest.raises(WorkflowError, match="did not become ready"):
        make_client().trigger("intelligence", "exec-1", ready_timeout_seconds=0, interval=0)
