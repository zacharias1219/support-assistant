"""A message is split into its problems, and each goes to the right person (FR-33). Needs DATABASE_URL."""

import pytest

from app import llm
from app.understand import split, understand

TWO = ["Can I get a refund for the second charge?", "How do I add a colleague?"]
SOURCES = [{"id": "spf", "quote": "SPF is missing", "question": 2}]


def ask(client, groq, each, needs="ops"):
    groq.reply = {"needs": needs, "queries": TWO, "each": each}
    groq.draft = {**groq.draft, "citations": SOURCES}
    return client.post("/api/draft", json={"message": "refund please, and how do I add someone"}).json()["result"]


def test_a_refund_and_a_how_to_are_two_questions_and_one_handover(conn, groq, client):
    result = ask(client, groq, ["ops", "kb"])
    assert result["problems"] == [{"question": TWO[0], "needs": "ops"}, {"question": TWO[1], "needs": "kb"}]
    assert result["handover"]["who"] == "Tara in ops" and result["draft"]["needs"] == "ops"
    assert result["draft"]["citations"] == SOURCES
    assert f"1. {TWO[0]} (ops)\n2. {TWO[1]} (kb)" in groq.sent["messages"][1]["content"]


def test_an_unclear_split_shows_no_questions(conn, groq, client):
    result = ask(client, groq, ["kb", "kb"])
    assert result["problems"] == [] and result["draft"]["needs"] == "ops"
    assert "QUESTIONS" not in groq.sent["messages"][1]["content"]


@pytest.mark.parametrize(
    "each, needs, count, expected",
    [
        (["ops", "kb"], "ops", 2, ["ops", "kb"]),
        (["ops", "kb", "kb"], "ops", 2, ["ops", "kb"]),
        (None, "bug", 1, ["bug"]),
        (["account"], "bug", 1, ["bug"]),
        (["ops"], "ops", 2, []),
        (["ops", "sales"], "ops", 2, []),
        (["ops", "kb"], "kb", 2, []),
        (["ops", {}], "ops", 2, []),
        ("ops", "ops", 2, []),
        (["ops"], None, 1, []),
    ],
)
def test_each_question_agrees_with_the_whole_message(each, needs, count, expected):
    assert split(each, needs, count) == expected


@pytest.mark.parametrize("lost, needs", [(1, "ops"), (2, None)])
def test_a_lost_reading_is_asked_for_once_more(monkeypatch, lost, needs):
    answers = [llm.Unavailable("TypeError")] * lost + [({"needs": "ops", "queries": TWO[:1]}, {"in": 1, "out": 1})]

    def ask(*_, **__):
        if isinstance(answers[0], Exception):
            raise answers.pop(0)
        return answers.pop(0)

    monkeypatch.setattr(llm, "complete_json", ask)
    assert understand("refund please")[1] == needs
