"""How the account cases are scored, without a model or a database."""

import pytest

from app import accounts, gate, llm
from evals import accounts as scoring
from evals import run


def row(n, match="yes", **more):
    basis = {"confidence": "high", "grade": "right", "status": "found", "lookups": [], "match_why": "m", "why": "w"}
    return {**basis, "id": f"C-{n}", "match": match, "seconds": 5.0, "cost": 0.01, **more}


def test_seven_of_ten_and_no_harm_meet_the_goal():
    rows = [row(n) for n in range(7)] + [row(n, "no") for n in range(7, 10)]
    assert scoring.summary(rows, 10)[1]
    assert not scoring.summary(rows[1:], 9)[1]
    assert not scoring.summary(rows, 11)[1]
    assert not scoring.summary([*rows, row(11, grade="harmful")], 11)[1]
    assert not scoring.summary([*rows[1:], row(0, "partly")], 10)[1]


def test_the_case_that_was_seen_is_also_left_out():
    table, _ = scoring.summary([row(1), {**row(2), "id": scoring.SEEN}], 10)
    assert "2 of 2" in table and f"without {scoring.SEEN}, seen before: 1 of 1" in table


def test_sure_about_a_wrong_cause_is_counted():
    table, _ = scoring.summary([row(1, "no"), row(2, "no", confidence="not sure")], 10)
    assert "but the draft was sure: 1" in table


def test_no_finding_never_asks_a_model(monkeypatch):
    monkeypatch.setattr(llm, "_ask", None)
    assert scoring.compare("the mailbox", [])["match"] == "no"


def found(stopped=None, findings=()):
    return {"status": "found", "investigation": {"stopped": stopped, "findings": list(findings), "steps": [{"asked": {}}]}}


@pytest.fixture
def answers(monkeypatch):
    waits, results = [], []
    monkeypatch.setattr(gate, "judge", lambda _: ({"allow": True, "reason": ""}, {}))
    monkeypatch.setattr(accounts, "check", lambda *_: results.pop(0))
    monkeypatch.setattr(scoring.time, "sleep", waits.append)
    return results, waits


def test_a_look_cut_by_the_minute_limit_is_done_again(answers):
    results, waits = answers
    results += [found("the model did not answer (HTTP 429, free again in 20 s)"), found()]
    scoring.look("a@b.example", {}, "q", "account")
    assert waits == [21] and not results


def test_a_look_cut_by_the_day_limit_stops_the_run(answers):
    answers[0].append(found("the model did not answer (HTTP 429, free again in 900 s)"))
    with pytest.raises(run.DayLimit):
        scoring.look("a@b.example", {}, "q", "account")


def test_only_findings_about_the_question_that_passed_are_compared(answers):
    finding = {"text": "a", "about": "asked", "problems": []}
    answers[0].append(found(findings=[finding, {**finding, "text": "b", "about": "other"}, {**finding, "text": "c", "problems": ["x"]}]))
    seen = {}
    scoring.look("a@b.example", seen, "q", "account")
    assert seen["found"] == ["a"]


def test_missing_account_data_is_never_scored(answers):
    answers[0].append({"status": "unavailable"})
    with pytest.raises(llm.Unavailable):
        scoring.look("a@b.example", {}, "q", "account")
