"""Traces go to memory here, never to Langfuse. Needs DATABASE_URL."""

import json
import logging
import uuid

import psycopg
import pytest
from conftest import FakeModel
from fastapi.testclient import TestClient
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from app import db, embedding, main, trace

EMAIL, PHONE = "lars.duarte@tidebridge.example", "+351 912 345 678"
MESSAGE = f"SPF is missing, write to {EMAIL} or call {PHONE}"
GOOD = {"reply": f"I wrote to {EMAIL}", "note": f"Call {PHONE}", "needs": "kb", "confidence": "high"}
GOOD["citations"] = [{"id": "spf", "quote": "SPF is missing"}]


@pytest.fixture
def spans(monkeypatch):
    """What would have been sent to Langfuse, by the time the app has stopped."""
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", f"pk-{uuid.uuid4()}")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-very-secret")
    memory, start = InMemorySpanExporter(), trace.start
    memory.shutdown = lambda: None
    monkeypatch.setattr(trace, "start", lambda: start(span_exporter=memory))
    yield memory.get_finished_spans
    trace._client = None


def ask(monkeypatch, message=MESSAGE):
    monkeypatch.setattr(embedding, "TextEmbedding", FakeModel)
    monkeypatch.setenv("APP_PASSCODE", "code")
    with TestClient(main.app) as client:
        client.post("/api/login", json={"passcode": "code"})
        return client.post("/api/draft", json={"message": message})


def test_every_stage_is_in_one_trace_with_time_tokens_cost_and_cards(conn, groq, spans, monkeypatch):
    groq.reply = {"queries": ["SPF missing"]}
    groq.draft = [{**GOOD, "reply": "Fixed by Friday"}, GOOD]
    assert ask(monkeypatch).status_code == 200

    everything = sorted(spans(), key=lambda s: s.start_time)
    judged = next(s for s in everything if s.name == "gate")  # it runs beside understand, so its place is not fixed
    assert "allow" in judged.attributes["langfuse.observation.output"]
    assert judged.parent.span_id == everything[0].context.span_id
    found = [s for s in everything if s is not judged]
    assert [s.name for s in found] == ["draft", "understand", "search", "write", "checks", "write", "checks", "claims"]
    assert len({s.context.trace_id for s in found}) == 1
    assert all(s.end_time > s.start_time and s.parent.span_id == found[0].context.span_id for s in found[1:])

    understand, search, write = (s.attributes for s in found[1:4])
    assert json.loads(write["langfuse.observation.usage_details"]) == {"input": 160, "output": 40}
    assert json.loads(understand["langfuse.observation.cost_details"])["total"] == pytest.approx(41.6e-6)
    assert write["langfuse.observation.model.name"] == "openai/gpt-oss-120b"
    cards = json.loads(search["langfuse.observation.output"])
    assert cards[0]["id"] == "spf" and len(cards) == 8
    assert "by Friday" in found[4].attributes["langfuse.observation.output"]


def test_no_email_phone_or_key_reaches_a_trace(conn, groq, spans, monkeypatch):
    groq.reply = {"queries": [f"who is {EMAIL}", PHONE]}
    groq.draft = GOOD
    assert EMAIL in ask(monkeypatch).json()["result"]["draft"]["reply"]  # Meera still sees it

    sent = " ".join(s.to_json() for s in spans())
    assert "[email]" in sent and "[phone]" in sent
    for private in (EMAIL, "tidebridge.example", PHONE, "912 345", "sk-very-secret"):
        assert private not in sent


def test_a_failure_is_traced_without_its_text(conn, groq, spans, monkeypatch):
    def down():
        raise psycopg.OperationalError(f"host secret-host, user {EMAIL}")

    monkeypatch.setattr(db, "connection", down)
    assert ask(monkeypatch).status_code == 503
    sent = " ".join(s.to_json() for s in spans())
    assert "OperationalError" in sent and "secret-host" not in sent and EMAIL not in sent


def test_a_groq_error_is_traced_with_its_status(conn, groq, spans, monkeypatch):
    groq.draft = 500
    assert ask(monkeypatch).status_code == 503
    assert any(s.attributes.get("langfuse.observation.status_message") == "HTTP 500" for s in spans())


def test_a_draft_does_not_need_langfuse(conn, groq, monkeypatch, caplog):
    groq.draft = GOOD
    with caplog.at_level(logging.WARNING):
        assert ask(monkeypatch).status_code == 200
    assert "drafts leave no traces" in caplog.text


def test_when_langfuse_is_down_the_draft_is_shown_and_the_failure_is_logged(conn, groq, monkeypatch, caplog):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", f"pk-{uuid.uuid4()}")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-very-secret")
    monkeypatch.setenv("LANGFUSE_BASE_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_TIMEOUT", "1")
    groq.draft = GOOD
    assert ask(monkeypatch).status_code == 200
    trace._client = None
    assert "export" in caplog.text.lower() and "sk-very-secret" not in caplog.text
