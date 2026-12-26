"""Every draft that a person must take over says who, why and what is missing. Needs DATABASE_URL."""

import pytest

from app import handover

ANSWER = {"reply": "We will look into it.", "note": "They were charged twice.", "confidence": "high", "citations": []}


def ask(client, groq, needs, **more):
    groq.reply = {"needs": needs, "queries": ["SPF missing"]}
    groq.draft = {**ANSWER, "needs": needs, **more}
    return client.post("/api/draft", json={"message": "hello"}).json()["result"]["handover"]


def looked(**changes):
    finding = {"text": "The sender is paused.", "about": "asked", "evidence": ["senders.1"], "problems": []}
    return {"status": "found", "investigation": {"findings": [finding], "unknown": "", "stopped": None, **changes}}


@pytest.mark.parametrize(("needs", "who"), [("ops", "Tara"), ("bug", "Rohan"), ("account", "account")])
def test_it_names_who_why_and_what_is_missing(conn, groq, client, needs, who):
    found = ask(client, groq, needs, missing="the date of the second charge")
    assert who in found["who"]
    assert found["why"] == "They were charged twice."
    assert found["missing"][0] == "the date of the second charge"


@pytest.mark.parametrize("needs", ["ops", "bug", "account"])
@pytest.mark.parametrize("missing", ["", None, ["a list"]])
def test_nothing_is_empty_when_the_writer_leaves_it_out(conn, groq, client, needs, missing):
    found = ask(client, groq, needs, missing=missing, note="")
    assert found["why"] and all(found["missing"])


def test_a_kb_answer_has_no_handover(conn, groq, client):
    assert ask(client, groq, "kb", citations=[{"id": "spf", "quote": "SPF is missing"}]) is None


def test_it_is_read_back_and_holds_nothing_private(conn, groq, client):
    groq.reply = {"needs": "ops", "queries": ["a"]}
    groq.draft = {**ANSWER, "needs": "ops", "missing": "whether lars@tidebridge.example is the Owner"}
    conversation = client.post("/api/draft", json={"message": "hello"}).json()["conversation"]
    saved = client.get(f"/api/conversations/{conversation}").json()[0]["result"]["handover"]
    assert saved["missing"][0] == "whether [email] is the Owner"


def draft(confidence="not sure"):
    return {**ANSWER, "needs": "account", "missing": "", "confidence": confidence}


def test_a_cause_that_was_found_needs_nobody():
    assert handover.summary(draft("high"), looked()) is None


def test_an_uncertain_account_hands_over_what_was_found():
    found = handover.summary(draft(), looked(unknown="Who paused it.", stopped="time"))
    assert found["found"] == ["The sender is paused."]
    assert "Who paused it." in found["missing"] and any("cut short" in m for m in found["missing"])


def test_a_finding_that_failed_its_check_is_not_handed_over():
    bad = {"text": "Invented.", "about": "asked", "evidence": ["x"], "problems": ["not read"]}
    assert handover.summary(draft("high"), looked(findings=[bad]))["found"] == []


def test_a_missing_email_is_asked_for():
    assert any("email" in m for m in handover.summary(draft(), {"status": "no email"})["missing"])
