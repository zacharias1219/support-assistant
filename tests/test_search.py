"""Needs DATABASE_URL. Works in a schema of its own, so real cards are never touched."""

import json

import httpx
import numpy as np
import psycopg
import pytest
from fastapi.testclient import TestClient

from app import db, embedding, ingest, llm, main
from app.search import KEYWORD, LIMIT, merge, search
from app.understand import understand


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


@pytest.fixture
def conn(monkeypatch):
    db.create_extension()
    real_connect = db.connect

    def connect():
        c = real_connect()
        c.execute("SET search_path TO search_test, public")
        c.commit()
        return c

    with real_connect() as c:
        c.execute("DROP SCHEMA IF EXISTS search_test CASCADE")
        c.execute("CREATE SCHEMA search_test")
    with connect() as c:
        ingest.ingest(CARDS, c, FakeModel())
    monkeypatch.setattr(db, "connect", connect)
    with connect() as c:
        yield c
    with real_connect() as c:
        c.execute("DROP SCHEMA search_test CASCADE")


@pytest.fixture
def groq(monkeypatch):
    """Answers like Groq. Set reply to a dict, a string or a status code."""

    class Groq:
        reply = {"queries": ["a query"]}
        sent = None

    def post(url, **kwargs):
        Groq.sent = kwargs["json"]
        if isinstance(Groq.reply, int):
            return httpx.Response(Groq.reply, request=httpx.Request("POST", url))
        content = Groq.reply if isinstance(Groq.reply, str) else json.dumps(Groq.reply)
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


def test_a_card_both_lists_like_beats_a_card_only_one_likes():
    # The workbook's example: A is 1st and 4th, B is 2nd in one list only.
    assert merge([["A"], ["x", "B", "y", "A"]])[0] == "A"


def test_exact_words_find_an_error_code(conn):
    found = search(conn, FakeModel(), ["550 5.7.26"])
    assert found[0]["id"] == "spf"
    assert found[0]["date"] == "2026-06-01" and found[0]["source"] == "docs/spf.md"


def test_one_matching_word_is_enough(conn):
    ids = [row[0] for row in conn.execute(KEYWORD, ("SPF record on my unicorn", 30))]
    assert ids == ["spf"]


def test_meaning_finds_a_card_that_shares_no_words(conn):
    assert search(conn, FakeModel(), ["charged twice"])[0]["id"] == "invoice"


def test_returns_8_pieces_and_no_duplicates_for_two_queries(conn):
    ids = [p["id"] for p in search(conn, FakeModel(), ["550 5.7.26", "charged twice"])]
    assert len(ids) == len(set(ids)) == LIMIT == 8
    assert {"spf", "invoice"} <= set(ids)


def test_odd_characters_are_searched_not_run(conn):
    for query in ["'; DROP TABLE cards; --", '"(:*&|!', "%s %(x)s", "🙂", "https://x.example/?a=1 & b | c", "the and of"]:
        assert len(search(conn, FakeModel(), [query])) == LIMIT


def test_understand_gives_one_to_three_queries(groq):
    groq.reply = {"queries": ["one", " two ", "", 3, "three", "four"]}
    assert understand("msg") == (["one", "two", "three"], {"in": 160, "out": 40})
    assert groq.sent["model"] == "openai/gpt-oss-20b"


@pytest.mark.parametrize("reply", [500, 429, 401, "not json", "[]", {}, {"queries": []}, {"queries": "x"}])
def test_a_bad_answer_falls_back_to_the_message(groq, reply):
    groq.reply = reply
    assert understand("its not working??")[0] == ["its not working??"]


def test_the_log_names_the_status_code(groq, caplog):
    groq.reply = 429
    understand("hello")
    assert "HTTP 429" in caplog.text


def test_without_a_key_nothing_is_sent_and_the_log_says_why(groq, monkeypatch, caplog):
    monkeypatch.delenv("GROQ_API_KEY")
    assert understand("hello")[0] == ["hello"]
    assert groq.sent is None and "GROQ_API_KEY is not set" in caplog.text


def test_the_page_gets_queries_pieces_and_seconds(conn, groq, client):
    groq.reply = {"queries": ["550 5.7.26"]}
    r = client.post("/api/pieces", json={"message": "bounce 550 5.7.26 ??"}).json()
    assert r["queries"] == ["550 5.7.26"] and r["pieces"][0]["id"] == "spf" and len(r["pieces"]) == 8
    assert set(r["seconds"]) == {"understand", "search"} and r["tokens"] == {"in": 160, "out": 40}


@pytest.mark.parametrize("message", ["", "   ", "x" * 10_001])
def test_empty_and_huge_messages_are_refused(client, groq, message):
    assert client.post("/api/pieces", json={"message": message}).status_code == 422
    assert groq.sent is None


def test_store_down_says_so_without_details(client, groq, monkeypatch):
    def down():
        raise psycopg.OperationalError("connection to secret-host failed")

    monkeypatch.setattr(db, "connect", down)
    r = client.post("/api/pieces", json={"message": "hello"})
    assert r.status_code == 503 and "knowledge base is unavailable" in r.json()["detail"]
    assert "secret-host" not in r.text


def test_search_is_closed_without_the_passcode(client):
    client.cookies.clear()
    assert client.post("/api/pieces", json={"message": "hello"}).status_code == 401
