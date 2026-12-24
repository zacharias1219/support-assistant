"""The practice exam never holds an exam case, and its sheet can be compared with the judge."""

from collections import Counter

import pytest

from app import ingest
from evals import practice


def test_160_cases_with_the_planned_mix_and_none_held_out():
    cases = practice.sample()
    ids = [case["id"] for case in cases]
    assert Counter(case["rung"] for case in cases) == practice.SAMPLE and len(set(ids)) == 160
    assert not set(ids) & ingest.heldout()[0]


def test_each_part_has_the_same_mix_and_the_order_never_changes():
    cases = practice.sample()
    for part in range(4):
        assert Counter(c["rung"] for c in cases[part * 40 : part * 40 + 40]) == {"kb": 15, "account": 10, "ops": 10, "bug": 5}
    assert cases == practice.sample()


def test_a_held_out_case_among_them_stops_it(monkeypatch):
    held_out = next(iter(ingest.heldout()[0]))
    rows = practice._rows
    monkeypatch.setattr(practice, "_rows", lambda name: [*rows(name), {"id": held_out}] if name == "ingest-set.jsonl" else rows(name))
    with pytest.raises(RuntimeError, match="held-out"):
        practice.sample()


def test_nothing_private_and_an_outdated_reply_names_its_fact():
    text = str(practice.sample())
    assert "@" not in text.replace("help@larkline.example", "") or "[email]" in text
    row = {"id": "x", "rung": "kb", "question": "mail a@b.example", "reply": "Growth is $99 a month."}
    made = practice.case(row, practice.facts.load()[0])
    assert made["question"] == "mail [email]" and made["key_facts"] == ["plan.growth.price"] and made["must_not_say"]


def test_the_graded_sheet_is_compared_with_the_judge():
    cases = {n: {"question": "q", "expected": practice.THEN + "sent"} for n in ("C-1", "C-2", "C-3")}
    rows = {n: {"id": n, "reply": "draft", "verdict": "right"} for n in cases}
    text = practice.sheet(list(rows.values()), cases)
    assert "right" not in text.split("\n\n", 2)[2]  # the judge's verdict is not shown
    graded = text.replace("Your grade:\n", "Your grade: Right\n", 1).replace("Your grade:\n", "Your grade: partly\n", 1)
    same, count, differ = practice.agreement(graded, rows)
    assert (same, count, len(differ)) == (1, 2, 1)
