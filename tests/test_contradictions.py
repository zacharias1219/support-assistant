"""The search for contradictions finds what is planted and nothing else (AC-26). Needs DATABASE_URL for the page's part."""

import json
from pathlib import Path

import pytest

from app import contradictions, facts

FACTS = facts.load()[0]
CARDS = [json.loads(line) for line in Path("kb/cards.jsonl").read_text(encoding="utf-8").splitlines()]


def keys(text):
    return [clash["fact"] for clash in contradictions.find(text, FACTS)]


def test_it_finds_exactly_the_cards_that_were_left_out_by_hand():
    found = {card["id"] for card in CARDS if contradictions.find(card["text"], FACTS)}
    assert found == {card["id"] for card in CARDS if card["stale"]}


def test_the_three_planted_ones_are_among_them():
    found = {key for card in CARDS for key in keys(card["text"])}
    assert {"trial.length_days", "plan.starter.seats", "credits.rollover"} <= found


@pytest.mark.parametrize(
    "text",
    [
        "Growth is $129 a month.",
        "Growth was $99 until September.",
        "Do unused credits carry over?",
        "Unused credits do not roll over.",
        "Growth includes 5 seats and an extra seat is $25.",
        "The free trial lasts 7 days.",
        "Your trial can be extended once by 7 days.",
    ],
)
def test_right_answers_and_questions_are_left_alone(text):
    assert keys(text) == []


def test_the_left_out_cards_hold_nothing_private_or_held_out():
    cards = json.loads(contradictions.LEFT_OUT.read_text(encoding="utf-8"))
    held_out = set(Path("docs/v0/heldout-ids.txt").read_text().split())
    assert {card["id"] for card in cards} == {card["id"] for card in CARDS if card["stale"]}
    assert not held_out & {card["id"] for card in cards}


def test_the_page_shows_both_texts_and_whether_the_card_is_used(conn, client):
    conn.execute("UPDATE cards SET text = 'The trial lasts 14 days.' WHERE id = 'spf'")
    conn.commit()
    found = client.get("/api/contradictions").json()
    assert found[0]["card"] == "spf" and found[0]["used"]
    assert "7 days" in found[0]["value"] and "14 days" in found[0]["says"]
    assert len([clash for clash in found if not clash["used"]]) >= 8
