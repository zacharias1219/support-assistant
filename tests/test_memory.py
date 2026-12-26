"""Conversations, follow-ups and feedback. Needs DATABASE_URL."""

import json
import uuid

import psycopg
import pytest
from langfuse import Langfuse

from app import claims, conversations, db, gate, llm, trace

SPF = [{"id": "spf", "quote": "SPF is missing"}]
GOOD = {"reply": "Reconnect the sender.", "note": "", "needs": "kb", "confidence": "high", "citations": SPF}


@pytest.fixture(autouse=True)
def finds_spf(groq):
    groq.reply = {"queries": ["SPF missing"]}
    groq.draft = GOOD


def ask(client, message, conversation=None):
    r = client.post("/api/draft", json={"message": message, "conversation": conversation})
    assert r.status_code == 200
    return r.json()


def read(client, conversation):
    return client.get(f"/api/conversations/{conversation}").json()


def test_a_follow_up_gives_both_models_the_earlier_messages(conn, client, monkeypatch):
    sent = []
    real = llm._ask

    def ask_and_note(model, messages, *rest):
        if messages[0]["content"] not in (gate.SYSTEM, claims.SYSTEM):
            sent.append(messages[1]["content"])
        return real(model, messages, *rest)

    monkeypatch.setattr(llm, "_ask", ask_and_note)
    first = ask(client, "my campaign sends nothing")
    ask(client, "still not working", first["conversation"])
    assert "my campaign sends nothing" in sent[2] and "still not working" in sent[2]
    assert "my campaign sends nothing" in sent[3] and "Reconnect the sender." in sent[3]


def test_a_new_conversation_sees_no_other_one(conn, client, groq):
    ask(client, "my campaign sends nothing")
    ask(client, "still not working")
    assert "my campaign" not in groq.sent["messages"][1]["content"]


def test_history_uses_what_was_sent_and_stays_short(conn, client):
    first = ask(client, "x" * 3000)
    client.post(f"/api/turns/{first['id']}/feedback", json={"rating": "sent something else", "sent": "I sent this"})
    for n in range(6):
        ask(client, f"message {n}", first["conversation"])
    history = conversations.history(conn, first["conversation"])
    assert [turn["customer"] for turn in history] == [f"message {n}" for n in range(1, 6)]

    other = ask(client, "x" * 3000)
    client.post(f"/api/turns/{other['id']}/feedback", json={"rating": "sent something else", "sent": "I sent this"})
    assert conversations.history(conn, other["conversation"]) == [{"customer": "x" * 1000, "reply": "I sent this"}]


def test_the_old_price_counts_from_an_earlier_message(conn, client, groq):
    cite = [{"id": "plan.growth.price_change_existing", "quote": "keep $99"}]
    first = ask(client, "I signed up for growth in march 2026")
    groq.draft = {**GOOD, "reply": "You keep $99.", "citations": cite}
    draft = ask(client, "why was I charged more?", first["conversation"])["result"]["draft"]
    assert draft["confidence"] == "high" and draft["retry"] is None


def test_when_understanding_fails_a_follow_up_searches_with_the_earlier_message_too(conn, client, groq):
    first = ask(client, "SPF")
    groq.reply = 500
    assert ask(client, "still not working", first["conversation"])["result"]["queries"] == ["SPF still not working"]


def test_conversations_are_listed_by_last_use_and_read_back(conn, client):
    a = ask(client, "first one")["conversation"]
    b = ask(client, "second one")["conversation"]
    again = ask(client, "more", a)
    assert again["conversation"] == a
    listed = client.get("/api/conversations").json()
    assert [(c["id"], c["title"]) for c in listed] == [(a, "first one"), (b, "second one")]
    turns = read(client, a)
    assert [t["message"] for t in turns] == ["first one", "more"]
    assert turns[1]["result"] == again["result"] and turns[1]["feedback"] is None


@pytest.mark.parametrize("rating", ["good", "bad", "sent something else"])
def test_feedback_is_still_there_after_a_reload(conn, client, rating):
    turn = ask(client, "hello")
    body = {"rating": rating, "reason": "too long", "sent": "Hi Lars"}
    assert client.post(f"/api/turns/{turn['id']}/feedback", json=body).status_code == 200
    assert read(client, turn["conversation"])[0]["feedback"] == body


def test_feedback_never_touches_the_cards(conn, client):
    before = conn.execute("SELECT count(*), max(text) FROM cards").fetchone()
    turn = ask(client, "hello")
    client.post(f"/api/turns/{turn['id']}/feedback", json={"rating": "bad", "sent": "A better answer"})
    assert conn.execute("SELECT count(*), max(text) FROM cards").fetchone() == before


def test_nothing_private_is_stored(conn, client, groq):
    groq.draft = {**GOOD, "reply": "Mail lars@tidebridge.example"}
    turn = ask(client, "I am lars@tidebridge.example, +351 912 345 678")
    client.post(f"/api/turns/{turn['id']}/feedback", json={"rating": "bad", "reason": "ask lars@tidebridge.example", "sent": "+351 912 345 678"})
    stored = conn.execute("SELECT string_agg(turns::text, ' ') FROM turns").fetchone()[0]
    assert "[email]" in stored and "[phone]" in stored
    assert "tidebridge" not in stored and "912" not in stored


def test_bad_requests_are_refused(conn, client):
    unknown = uuid.uuid4()
    assert client.get(f"/api/conversations/{unknown}").status_code == 404
    assert client.post(f"/api/turns/{unknown}/feedback", json={"rating": "good"}).status_code == 404
    turn = ask(client, "hello")
    assert client.post(f"/api/turns/{turn['id']}/feedback", json={"rating": "great"}).status_code == 422
    client.cookies.clear()
    assert client.get("/api/conversations").status_code == 401
    assert client.post(f"/api/turns/{turn['id']}/feedback", json={"rating": "good"}).status_code == 401


def test_a_draft_that_cannot_be_saved_is_still_shown(conn, client, monkeypatch):
    def fail(*_):
        raise psycopg.OperationalError

    monkeypatch.setattr(conversations, "save", fail)
    answer = ask(client, "hello")
    assert answer["id"] is None and answer["result"]["draft"]["reply"] == GOOD["reply"]


def test_with_the_store_down_every_page_call_says_so(conn, client, monkeypatch):
    def down():
        raise psycopg.OperationalError

    monkeypatch.setattr(db, "connection", down)
    some = uuid.uuid4()
    assert client.get("/api/conversations").status_code == 503
    assert client.post(f"/api/turns/{some}/feedback", json={"rating": "good"}).status_code == 503
    r = client.post("/api/draft", json={"message": "hi", "conversation": str(some)})
    assert r.status_code == 503 and "Your message is still here" in r.json()["detail"]


def test_feedback_goes_on_the_drafts_own_trace_masked(conn, client, monkeypatch):
    scores = []

    class Client:
        def create_score(self, **score):
            scores.append(score)

    turn = ask(client, "hello")
    conn.execute("UPDATE turns SET trace = 'abc'")
    conn.commit()
    monkeypatch.setattr(trace, "_client", Client())
    client.post(f"/api/turns/{turn['id']}/feedback", json={"rating": "bad", "reason": "ask lars@tidebridge.example"})
    monkeypatch.setattr(trace, "_client", None)
    assert scores[0]["trace_id"] == "abc" and scores[0]["score_id"] == turn["id"] and scores[0]["value"] == "bad"
    assert "[email]" in scores[0]["comment"] and "tidebridge" not in json.dumps(scores)
    assert set(scores[0]) <= set(Langfuse.create_score.__annotations__)
