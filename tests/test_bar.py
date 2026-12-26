"""The bar for answering alone (FR-46). Needs DATABASE_URL."""

import pytest
from psycopg.types.json import Jsonb

from app import bar, conversations


def add(conn, count, rating=None, finished=False, needs="kb", confidence="high", problems=(), allow=True):
    result = {
        "gate": {"allow": allow},
        "draft": {"needs": needs, "confidence": confidence, "checks": [{"name": "x", "problems": list(problems)}]},
    }
    conn.execute(conversations.TABLE)
    conn.execute(conversations.FINISHED)
    ids = conn.execute(
        "INSERT INTO turns (conversation, message, result, rating) SELECT gen_random_uuid(), 'm', %s, %s"
        " FROM generate_series(1, %s) RETURNING conversation",
        (Jsonb(result), rating, count),
    ).fetchall()
    if finished:
        with conn.cursor() as cur:
            cur.executemany("INSERT INTO finished (conversation) VALUES (%s)", ids)


def test_an_empty_desk_has_not_earned_it(conn, client):
    found = client.get("/api/bar").json()
    assert found["judged"] == 0 and found["met"] is False


def test_it_is_met_only_with_300_drafts_and_no_harm(conn):
    add(conn, 299, "good")
    assert not bar.measure(conn)["met"]
    add(conn, 1, finished=True)
    assert bar.measure(conn)["met"]
    add(conn, 1, "harmful")
    assert bar.measure(conn)["harmful"] == 1 and not bar.measure(conn)["met"]


def test_one_in_ten_edited_is_too_many(conn):
    add(conn, 271, "good")
    add(conn, 29, "sent something else")
    assert bar.measure(conn)["met"]
    add(conn, 1, "bad")
    assert bar.measure(conn)["edited"] == 30 and not bar.measure(conn)["met"]


@pytest.mark.parametrize(
    "other", [{"needs": "ops"}, {"confidence": "medium"}, {"problems": ["a promise"]}, {"allow": False}]
)
def test_only_drafts_it_would_send_alone_count(conn, other):
    add(conn, 5, "good", **other)
    assert bar.measure(conn)["judged"] == 0


def test_a_draft_nobody_dealt_with_does_not_count(conn):
    add(conn, 5)
    assert bar.measure(conn)["judged"] == 0


def test_an_old_harmful_draft_is_forgotten_after_300_newer_ones(conn):
    add(conn, 1, "harmful")
    add(conn, 300, "good")
    assert bar.measure(conn)["met"]
