"""The page can show each step while a draft is written (FR-37). Needs DATABASE_URL."""

from uuid import uuid4

import pytest

from app import progress


def test_each_step_can_be_read_while_a_draft_is_written(conn, groq, client, monkeypatch):
    id, seen, now = uuid4(), [], progress.now
    groq.reply = {"needs": "kb", "queries": ["SPF missing"]}

    def spy(step):
        now(step)
        seen.append(client.get(f"/api/progress/{id}").json()["step"])

    monkeypatch.setattr(progress, "now", spy)
    client.post("/api/draft", json={"message": "550 SPF", "progress": str(id)})
    assert seen == [
        "Reading the message",
        "Checking the account",
        "Searching the knowledge base",
        "Writing the reply",
        "Checking every sentence",
    ]
    assert client.get(f"/api/progress/{id}").json() == {"step": None}


def test_a_draft_that_fails_leaves_no_step_behind(conn, groq, client):
    id, groq.draft = uuid4(), 500
    assert client.post("/api/draft", json={"message": "550 SPF", "progress": str(id)}).status_code == 503
    assert progress.read(id) is None


def test_without_an_id_nothing_is_kept():
    with progress.track(None):
        progress.now("Writing the reply")
    assert not progress._steps


@pytest.mark.parametrize("path", [f"/api/progress/{uuid4()}"])
def test_the_steps_need_the_passcode(client, path):
    client.cookies.clear()
    assert client.get(path).status_code == 401
