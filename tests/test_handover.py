"""Who must act is asked twice: first by the understand step, then by the writer. Needs DATABASE_URL."""

import httpx
import pytest

from app import llm
from app.checks import PROMISES
from app.understand import understand

SPF = [{"id": "spf", "quote": "SPF is missing"}]
ANSWERED = {"reply": "Do it in Settings.", "note": "", "needs": "kb", "confidence": "high", "citations": SPF}


def ask(client, groq, first, **draft):
    groq.reply = {"needs": first, "queries": ["SPF missing"]}
    groq.draft = {**ANSWERED, **draft}
    return client.post("/api/draft", json={"message": "hello"}).json()["result"]["draft"]


def test_ops_is_handed_over_even_when_the_writer_would_answer(conn, groq, client):
    draft = ask(client, groq, "ops")
    assert draft["needs"] == "ops" and draft["confidence"] == "not sure"
    assert 'needs is "ops"' in groq.sent["messages"][1]["content"]


@pytest.mark.parametrize("first", ["account", "bug"])
def test_the_writer_hears_a_doubt_and_decides(conn, groq, client, first):
    assert ask(client, groq, first)["needs"] == "kb"
    assert f'("{first}")' in groq.sent["messages"][1]["content"]
    draft = ask(client, groq, first, needs=first)
    assert draft["needs"] == first and draft["confidence"] == "not sure"


@pytest.mark.parametrize("first", ["kb", "sales", None, ["ops"]])
def test_without_a_doubt_the_writer_hears_nothing(conn, groq, client, first):
    assert ask(client, groq, first)["confidence"] == "high"
    assert "FIRST READER" not in groq.sent["messages"][1]["content"]


def test_a_second_try_is_handed_over_too(conn, groq, client):
    groq.reply = {"needs": "ops", "queries": ["SPF missing"]}
    groq.draft = [{**ANSWERED, "reply": "Fixed by Friday"}, ANSWERED]
    draft = client.post("/api/draft", json={"message": "hello"}).json()["result"]["draft"]
    assert draft["retry"] == "done" and draft["needs"] == "ops" and draft["confidence"] == "not sure"


def test_understand_says_who_must_act(groq):
    groq.reply = {"needs": "ops", "queries": ["a"]}
    assert understand("hello")[1] == "ops"
    groq.reply = 500
    assert understand("hello")[1] is None


@pytest.mark.parametrize(
    "promise",
    [
        "I'll write to you once that's done.",
        "We will tell you when it is fixed.",
        "The team will get it back to normal.",
        "I'll have this sorted for you.",
    ],
)
def test_a_promised_result_is_a_promise(promise):
    assert PROMISES.search(promise)


@pytest.mark.parametrize(
    "fine",
    [
        "Our team will look into it and reply here.",
        "To get it working, reconnect the sender.",
        "Press Resume when the sender is connected.",
        "I'll pass this to our operations team.",
    ],
)
def test_saying_who_looks_at_it_is_not_a_promise(fine):
    assert not PROMISES.search(fine)


@pytest.mark.parametrize(("second", "works"), [(200, True), (400, False)])
def test_broken_json_from_groq_is_asked_for_once_more(monkeypatch, second, works):
    good = {"choices": [{"message": {"content": "{}"}}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
    broken = {"error": {"code": "json_validate_failed"}}
    answers = [(400, broken), (second, good if works else broken)]

    def post(url, **_):
        status, body = answers.pop(0)
        return httpx.Response(status, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(llm.httpx, "post", post)
    monkeypatch.setenv("GROQ_API_KEY", "test")
    if works:
        assert llm._ask("m", [], 10)[0] == {}
    else:
        with pytest.raises(llm.Unavailable, match="HTTP 400"):
            llm._ask("m", [], 10)
    assert not answers
