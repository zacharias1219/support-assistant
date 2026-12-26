"""What the desk needs from the server: how to sort a conversation, and that finished stays finished. Needs DATABASE_URL."""

from uuid import uuid4

import pytest


pytestmark = pytest.mark.usefixtures("groq")


def ask(client, message="550 SPF", conversation=None):
    return client.post("/api/draft", json={"message": message, "conversation": conversation}).json()


def desk(client):
    return {row["id"]: row for row in client.get("/api/conversations").json()}


def finish(client, conversation, finished=True):
    return client.put(f"/api/conversations/{conversation}/finished", json={"finished": finished}).status_code


def test_finished_is_kept_and_can_be_undone(conn, client):
    id = ask(client)["conversation"]
    assert desk(client)[id]["finished"] is None
    assert finish(client, id) == 200 and finish(client, id) == 200
    assert desk(client)[id]["finished"]
    assert finish(client, id, False) == 200
    assert desk(client)[id]["finished"] is None


def test_a_new_message_puts_the_conversation_back(conn, client):
    id = ask(client)["conversation"]
    finish(client, id)
    ask(client, "one more thing", id)
    assert desk(client)[id]["finished"] is None


def test_the_latest_draft_decides_how_it_is_sorted(conn, groq, client):
    good, groq.reply = groq.draft, {"queries": ["SPF missing"]}
    id = ask(client)["conversation"]
    assert (desk(client)[id]["needs"], desk(client)[id]["confidence"], desk(client)[id]["failed"]) == ("kb", "high", False)
    groq.draft = {**good, "needs": "ops"}
    ask(client, "and a refund please", id)
    assert (desk(client)[id]["needs"], desk(client)[id]["confidence"]) == ("ops", "not sure")
    groq.draft = {**good, "reply": "We will refund you $5 by Friday."}
    ask(client, "when", id)
    assert desk(client)[id]["failed"]


def test_an_open_conversation_is_not_pushed_out_by_finished_ones(conn, client):
    first = ask(client, "the oldest")["conversation"]
    for n in range(22):
        finish(client, ask(client, f"done {n}")["conversation"])
    listed = desk(client)
    assert first in listed and sum(row["finished"] is not None for row in listed.values()) == 20


@pytest.mark.parametrize("finished", [True, False])
def test_a_conversation_that_does_not_exist(conn, client, finished):
    assert finish(client, uuid4(), finished) == 404


def test_it_needs_the_passcode(conn, client):
    client.cookies.clear()
    assert finish(client, uuid4()) == 401
