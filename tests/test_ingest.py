"""Needs DATABASE_URL. Works in a schema of its own, so real cards are never touched."""

import numpy as np
import pytest

from app import db, embedding, ingest
from app.masking import mask


class FakeModel:
    def passage_embed(self, texts):
        return [np.full(embedding.DIMENSION, len(t), dtype=np.float32) for t in texts]


class BrokenModel:
    def passage_embed(self, texts):
        return [np.zeros(3, dtype=np.float32) for _ in texts]


@pytest.fixture
def conn():
    db.create_extensions()
    with db.connect() as c:
        c.execute("DROP SCHEMA IF EXISTS ingest_test CASCADE")
        c.execute("CREATE SCHEMA ingest_test")
        c.execute("SET search_path TO ingest_test, public")
        c.commit()
        yield c
        c.rollback()
        c.execute("DROP SCHEMA ingest_test CASCADE")


def card(**changes):
    return {
        "id": "C-new", "kind": "conversation", "source": "somewhere", "date": "2026-06-01",
        "text": "Q: hello\nA: hi", "promise": False, "stale": [], **changes,
    }


def stored(conn):
    return conn.execute("SELECT id, date, text FROM cards ORDER BY id").fetchall()


def test_the_real_cards_are_stored_without_heldout_stale_or_personal_data(conn, capsys):
    cards = ingest.read_jsonl(ingest.CARDS)
    count = ingest.ingest(cards, conn, FakeModel())
    out = capsys.readouterr().out
    assert "held-out check: 0 overlap" in out and f"stored: {count} cards" in out

    rows = stored(conn)
    ids, _ = ingest.heldout()
    assert len(rows) == count == sum(not c["stale"] for c in cards)
    assert not {r[0] for r in rows} & ids
    assert not any(c["stale"] for c in cards if c["id"] in {r[0] for r in rows})
    assert all(mask(r[2])[1:] == (0, 0) for r in rows)


@pytest.mark.parametrize("by", ["id", "source"])
def test_a_planted_heldout_card_stops_the_ingest_and_keeps_the_old_cards(conn, capsys, by):
    ingest.ingest([card()], conn, FakeModel())
    ids, links = ingest.heldout()
    planted = card(id=min(ids)) if by == "id" else card(id="C-other", source=min(links))
    with pytest.raises(SystemExit, match="nothing stored"):
        ingest.ingest([planted], conn, FakeModel())
    assert "held-out check: 1 overlap" in capsys.readouterr().out
    assert [r[0] for r in stored(conn)] == ["C-new"]


def test_running_twice_replaces_instead_of_adding(conn):
    ingest.ingest([card(), card(id="C-gone")], conn, FakeModel())
    ingest.ingest([card(text="newer")], conn, FakeModel())
    assert [(r[0], r[2]) for r in stored(conn)] == [("C-new", "newer")]


def test_a_failure_half_way_keeps_the_old_cards(conn):
    ingest.ingest([card()], conn, FakeModel())
    with pytest.raises(Exception, match="dimensions"):
        ingest.ingest([card(id="C-bad")], conn, BrokenModel())
    assert [r[0] for r in stored(conn)] == ["C-new"]


def test_personal_data_is_masked_before_storing(conn):
    ingest.ingest([card(text="I am dana@acme.example, call +1 555 010 0199")], conn, FakeModel())
    assert stored(conn)[0][2] == "I am [email], call [phone]"


@pytest.mark.parametrize("text", ["(555) 010-0199", "555.010.0199", "+44 20 7946 0958"])
def test_phone_formats(text):
    assert mask(f"call {text} now")[0] == "call [phone] now"


@pytest.mark.parametrize("text", ["2026-12-23 10", "20,000 credits", "$1,170", "30/day", "550 5.7.26", "10 12 14"])
def test_not_phones(text):
    assert mask(text) == (text, 0, 0)


def test_only_the_public_help_address_is_kept():
    text = "help@larkline.example dana@larkline.example xhelp@larkline.example help@larkline.example.com"
    assert mask(text)[0] == "help@larkline.example [email] [email] [email]"
