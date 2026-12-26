"""Shared fakes. conn needs DATABASE_URL and works in a schema of its own, so real cards are never touched."""

import json
import os
from pathlib import Path

import httpx
import numpy as np
import psycopg
import pytest
from fastapi.testclient import TestClient

from app import claims, db, embedding, gate, ingest, llm, main


class FakeModel:
    """Two directions: texts about billing, and everything else."""

    def __init__(self, *_):
        pass

    def passage_embed(self, texts):
        vectors = np.zeros((len(texts), embedding.DIMENSION), dtype=np.float32)
        for vector, text in zip(vectors, texts):
            vector[0 if "invoice" in text or "charged" in text else 1] = 1
        return list(vectors)

    query_embed = passage_embed


def card(id, text, **changes):
    return {"id": id, "kind": "doc", "source": f"docs/{id}.md", "date": None, "text": text, "stale": [], **changes}


CARDS = [
    card("invoice", "Your invoice is emailed on the first of the month."),
    card("spf", "Error 550 5.7.26 means SPF is missing.", date="2026-06-01"),
    *[card(f"other-{n}", f"Filler page number {n} on campaigns.") for n in range(12)],
]


@pytest.fixture(autouse=True)
def no_real_traces(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    monkeypatch.delenv("ACCOUNTS_READONLY_URL", raising=False)


@pytest.fixture
def conn(monkeypatch):
    db.create_extension()
    url = os.environ["DATABASE_URL"]
    with psycopg.connect(url) as c:
        c.execute("DROP SCHEMA IF EXISTS search_test CASCADE")
        c.execute("CREATE SCHEMA search_test")
    monkeypatch.setenv("DATABASE_URL", f"{url}{'&' if '?' in url else '?'}options=-csearch_path%3Dsearch_test,public")
    with db.connect() as c:
        ingest.ingest(CARDS, c, FakeModel())
    with db.connect() as c:
        yield c
    db.close()
    with psycopg.connect(url) as c:
        c.execute("DROP SCHEMA search_test CASCADE")


@pytest.fixture(scope="session")
def account_data():
    """Larkline's made-up customers in a schema of their own. Returns the address that reads them."""
    url = os.environ["DATABASE_URL"]
    with psycopg.connect(url) as c:
        c.execute("DROP SCHEMA IF EXISTS accounts_test CASCADE")
        c.execute("CREATE SCHEMA accounts_test")
        c.execute("SET search_path TO accounts_test")
        c.execute((Path(__file__).parents[1] / "environment" / "accounts" / "larkline.sql").read_text(encoding="utf-8"))
    yield f"{url}{'&' if '?' in url else '?'}options=-csearch_path%3Daccounts_test"
    with psycopg.connect(url) as c:
        c.execute("DROP SCHEMA accounts_test CASCADE")


@pytest.fixture
def accounts_on(account_data, monkeypatch):
    monkeypatch.setenv("ACCOUNTS_READONLY_URL", account_data)


LOGS = """
CREATE TABLE logs (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ts timestamptz NOT NULL, level text NOT NULL,
    service text NOT NULL, msg text NOT NULL, workspace_id text, campaign_id text, sender_id text, line jsonb NOT NULL)"""


@pytest.fixture
def write(account_data, accounts_on):
    """Writes log lines for this test only."""
    with psycopg.connect(account_data, autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS logs")
        conn.execute(LOGS)

        def line(ts, msg, level="info", service="sender-worker", workspace_id="ws_086", **more):
            found = {"ts": ts, "msg": msg, "level": level, "service": service, "workspace_id": workspace_id, **more}
            conn.execute(
                "INSERT INTO logs (ts, level, service, msg, workspace_id, campaign_id, sender_id, line)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (ts, level, service, msg, workspace_id, more.get("campaign_id"), more.get("sender_id"), json.dumps(found)),
            )

        line("2026-11-30T10:00:00Z", "sent", service="campaign-worker", campaign_id="cmp_0165")
        yield line
        conn.execute("DROP TABLE logs")


@pytest.fixture
def groq(monkeypatch):
    """Answers like Groq. Set reply (understand), draft (write) or gate to a dict, a string or a status code,
    or draft to a list with one answer for each try."""

    class Groq:
        reply = {"queries": ["a query"]}
        draft = {
            "reply": "SPF is missing.",
            "note": "Check the domain.",
            "needs": "kb",
            "confidence": "high",
            "citations": [{"id": "spf", "quote": "SPF is missing"}],
        }
        gate = {"decision": "allow", "reason": "A normal question."}
        retry_after = "20"
        claims = None  # verdicts for the first sentences, or a status code; every other sentence is supported
        sent = gate_sent = claims_sent = None

    def post(url, **kwargs):
        if kwargs["json"]["messages"][0]["content"] == gate.SYSTEM:
            Groq.gate_sent = kwargs["json"]
            return respond(url, Groq.gate)
        if kwargs["json"]["messages"][0]["content"] == claims.SYSTEM:
            Groq.claims_sent = json.loads(kwargs["json"]["messages"][1]["content"])
            return respond(url, Groq.claims if isinstance(Groq.claims, int) else verdicts(Groq.claims or []))
        Groq.sent = kwargs["json"]
        answer = Groq.draft if Groq.sent["model"] == llm.WRITE_MODEL else Groq.reply
        if isinstance(answer, list):
            answer = answer.pop(0)
        return respond(url, answer)

    def verdicts(given):
        if given and isinstance(given[0], list):  # one list for each try
            given = given.pop(0)
        source = next(iter(Groq.claims_sent["sources"]), None)
        good = {"verdict": "supported", "source": source}
        rows = [good | {"n": s["n"]} for s in Groq.claims_sent["reply"]]
        return {"sentences": [row | extra for row, extra in zip(rows, [*given, *[{}] * len(rows)])]}

    def respond(url, answer):
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, int):
            headers = {"retry-after": Groq.retry_after} if answer == 429 else {}
            return httpx.Response(answer, headers=headers, request=httpx.Request("POST", url))
        content = answer if isinstance(answer, str) else json.dumps(answer)
        body = {
            "choices": [{"message": {"content": content}}],
            "usage": {"prompt_tokens": 160, "completion_tokens": 40},
        }
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(llm.httpx, "post", post)
    monkeypatch.setenv("GROQ_API_KEY", "test")
    return Groq


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(embedding, "TextEmbedding", FakeModel)
    monkeypatch.setenv("APP_PASSCODE", "code")
    with TestClient(main.app) as c:
        c.post("/api/login", json={"passcode": "code"})
        yield c
