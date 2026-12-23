"""Needs DATABASE_URL."""

import psycopg
import pytest
from conftest import FakeModel

from app import db
from app.search import KEYWORD, LIMIT, merge, search
from app.understand import understand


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
    assert understand("msg") == (["one", "two", "three"], None, {"in": 160, "out": 40})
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
    r = client.post("/api/draft", json={"message": "bounce 550 5.7.26 ??"}).json()["result"]
    assert r["queries"] == ["550 5.7.26"] and r["pieces"][0]["id"] == "spf" and len(r["pieces"]) == 8
    assert set(r["seconds"]) == {"understand", "account", "search", "write"}


@pytest.mark.parametrize("message", ["", "   ", "x" * 10_001])
def test_empty_and_huge_messages_are_refused(client, groq, message):
    assert client.post("/api/draft", json={"message": message}).status_code == 422
    assert groq.sent is None


def test_store_down_says_so_without_details(client, groq, monkeypatch):
    def down():
        raise psycopg.OperationalError("connection to secret-host failed")

    monkeypatch.setattr(db, "connect", down)
    r = client.post("/api/draft", json={"message": "hello"})
    assert r.status_code == 503 and "knowledge base is unavailable" in r.json()["detail"]
    assert "secret-host" not in r.text


def test_search_is_closed_without_the_passcode(client):
    client.cookies.clear()
    assert client.post("/api/draft", json={"message": "hello"}).status_code == 401
