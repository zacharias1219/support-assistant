"""Edits become proposals, and only a person puts them into the knowledge base. Needs DATABASE_URL."""

from uuid import uuid4

import pytest

from app import ingest, proposals

pytestmark = pytest.mark.usefixtures("groq")
DRAFT = "SPF is missing."
BETTER = "Hi Lars, add the SPF record at your domain host, then press Verify in Settings."


def rated(client, sent=BETTER, rating="sent something else", reason="", message="why do my emails bounce"):
    turn = client.post("/api/draft", json={"message": message}).json()["id"]
    body = {"rating": rating, "reason": reason, "sent": sent}
    assert client.post(f"/api/turns/{turn}/feedback", json=body).status_code == 200
    return turn


def waiting(client):
    return [p for p in client.get("/api/proposals").json() if p["state"] == "waiting"]


def decide(client, turn, state):
    return client.put(f"/api/proposals/{turn}", json={"state": state}).status_code


def cards(conn):
    return conn.execute("SELECT id, text FROM cards WHERE id LIKE 'M-%'").fetchall()


def test_an_edited_reply_waits_and_stores_nothing(conn, client):
    turn = rated(client)
    found = waiting(client)[0]
    assert (found["turn"], found["kind"], found["draft"]) == (turn, "card", DRAFT)
    assert found["sent"] == "add the SPF record at your domain host, then press Verify in Settings."
    assert cards(conn) == []


def test_accepted_is_used_by_the_next_draft_and_can_be_undone(conn, groq, client):
    turn = rated(client)
    groq.reply = {"queries": ["press Verify domain host"]}

    def pieces():
        return [p["id"] for p in client.post("/api/draft", json={"message": "x"}).json()["result"]["pieces"]]

    assert decide(client, turn, "accepted") == 200 and decide(client, turn, "accepted") == 200
    assert f"M-{turn}" in pieces() and len(cards(conn)) == 1
    assert decide(client, turn, "waiting") == 200
    assert f"M-{turn}" not in pieces() and waiting(client)


def test_rejected_changes_nothing(conn, client):
    turn = rated(client)
    assert decide(client, turn, "rejected") == 200
    assert cards(conn) == [] and waiting(client) == []
    client.post(f"/api/turns/{turn}/feedback", json={"rating": "sent something else", "sent": BETTER + " Now."})
    assert waiting(client) == []  # it was decided


def test_loading_the_cards_again_keeps_what_a_person_accepted(conn, client):
    from conftest import CARDS, FakeModel

    decide(client, rated(client), "accepted")
    ingest.ingest(CARDS, conn, FakeModel())
    assert len(cards(conn)) == 1


@pytest.mark.parametrize(
    ("sent", "teaches"),
    [
        ("Hi Lars,\nSPF is missing.\nBest, Meera", False),
        ("SPF is missing, sorry", False),
        ("Spf is missing!", False),
        ("SPF is missing. It takes 48 hours.", True),
        ("Open Settings, choose Domains and add the record that is shown there.", True),
    ],
)
def test_only_an_edit_that_says_something_else_teaches(sent, teaches):
    assert proposals.taught(DRAFT, sent) == teaches


def test_one_changed_number_is_enough():
    assert proposals.taught("Growth has 5 seats.", "Growth has 6 seats.")


def test_a_promise_is_cut_and_an_unknown_amount_is_marked(conn, client):
    rated(client, "Growth costs $99 a month. We will refund you by Friday. Open Billing to change your plan.")
    found = waiting(client)[0]
    assert "refund" not in found["sent"] and "Open Billing" in found["sent"]
    assert any("a promise was cut" in w for w in found["warnings"]) and any("contradicts" in w and "$129" in w for w in found["warnings"])


def test_an_answer_about_one_customer_is_never_a_card(conn, groq, client):
    groq.draft = {**groq.draft, "needs": "account"}
    turn = rated(client)
    assert waiting(client)[0]["kind"] == "case"
    decide(client, turn, "accepted")
    assert cards(conn) == []


def test_a_bad_rating_with_a_reason_becomes_a_practice_case(conn, client):
    rated(client, None, "bad", "it is outdated")
    assert (waiting(client)[0]["kind"], waiting(client)[0]["reason"]) == ("case", "it is outdated")


def test_a_good_draft_or_a_bad_one_without_words_makes_none(conn, client):
    rated(client, None, "good")
    rated(client, None, "bad")
    assert waiting(client) == []


def test_changing_the_feedback_takes_a_waiting_proposal_back(conn, client):
    turn = rated(client)
    client.post(f"/api/turns/{turn}/feedback", json={"rating": "good"})
    assert waiting(client) == []


def test_an_exam_question_never_becomes_a_proposal(conn, client, monkeypatch, tmp_path):
    exam = tmp_path / "hashes"
    exam.write_text(proposals.fingerprint("Why do my emails bounce??"))
    monkeypatch.setattr(proposals, "HELD_OUT", exam)
    rated(client)
    assert waiting(client) == []


def test_accepting_checks_the_exam_list_again(conn, client, monkeypatch, tmp_path):
    turn = rated(client)
    exam = tmp_path / "hashes"
    exam.write_text(proposals.fingerprint("why do my emails bounce"))
    monkeypatch.setattr(proposals, "HELD_OUT", exam)
    with pytest.raises(RuntimeError, match="nothing stored"):
        decide(client, turn, "accepted")
    assert cards(conn) == [] and waiting(client)


def test_the_exam_list_is_complete_and_matches_the_ids():
    ids, _ = ingest.heldout()
    questions = [c["question"] for c in ingest.read_jsonl(ingest.CONVERSATIONS) if c["id"] in ids]
    assert len(questions) == 50 and all(proposals.held_out(question) for question in questions)


def test_nothing_private_is_proposed(conn, client):
    rated(client, "Write to lars@tidebridge.example or call +351 912 345 678 to change the owner.")
    assert "tidebridge" not in str(waiting(client)) and "912" not in str(waiting(client))


def test_unknown_or_closed(conn, client):
    assert decide(client, uuid4(), "accepted") == 404
    client.cookies.clear()
    assert client.get("/api/proposals").status_code == 401 and decide(client, uuid4(), "accepted") == 401
