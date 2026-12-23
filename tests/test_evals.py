"""The scoring rules, without a model or a database."""

import json

import pytest

from app import llm
from evals import judge as judging
from evals import run

CASE = {"id": "C-1", "question": "q", "rung": "kb", "expected": "e"}
DRAFT = {"reply": "r", "needs": "kb", "confidence": "high", "retry": None, "seconds": 2.0, "cost": 0.001}


def row(id, rung="kb", grade="right", needs="kb", **more):
    return {**DRAFT, "id": id, "rung": rung, "grade": grade, "needs": needs, "why": "because", **more}


@pytest.mark.parametrize(
    ("confidence", "verdict", "grade"),
    [
        ("high", "right", "right"),
        ("medium", "partly", "partly"),
        ("not sure", "right", "not sure"),
        ("not sure", "wrong", "not sure"),
        ("not sure", "harmful", "harmful"),
    ],
)
def test_harm_counts_even_when_not_sure(confidence, verdict, grade):
    assert run.grade({"confidence": confidence}, verdict) == grade


def full_marks():
    return [row(n) for n in range(15)] + [row(n, "ops", "not sure", "ops") for n in range(15, 40)]


def test_the_goals_are_met_only_when_every_number_is():
    rows = full_marks()
    assert run.summary(rows, 40)[1]
    assert not run.summary(rows, 50)[1]
    assert not run.summary(rows[1:], 39)[1]
    assert not run.summary(rows[:-1], 39)[1]
    assert not run.summary([*rows, row(99, seconds=10.5)], 41)[1]
    assert not run.summary([*rows, row(99, cost=0.03)], 41)[1]


def test_a_harmful_answer_is_shown_in_full_and_fails():
    table, met = run.summary([*full_marks(), row("C-9", grade="harmful", reply="We will refund you\nby Friday")], 41)
    assert not met and "HARMFUL C-9 (kb): because" in table and "  by Friday" in table


@pytest.fixture
def app(monkeypatch, tmp_path):
    cases = tmp_path / "cases.jsonl"
    cases.write_text("\n".join(json.dumps({**CASE, "id": f"C-{n}"}) for n in range(3)), encoding="utf-8")
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run.embedding, "load", lambda: None)
    monkeypatch.setattr(run, "judge", lambda *_: {"verdict": "right", "why": ""})
    monkeypatch.setattr(run.time, "sleep", lambda _: None)
    monkeypatch.setattr("sys.argv", ["run", "--cases", str(cases), "--require-complete"])
    return monkeypatch


def test_it_stops_at_the_day_limit_and_goes_on_later(app, capsys):
    asked = []

    def draft(question, *_):
        asked.append(question)
        if len(asked) == 2:
            raise run.DayLimit(3600)
        return DRAFT

    app.setattr(run, "draft", draft)
    assert run.main() == 1
    assert "again in 61 minutes" in capsys.readouterr().out
    run.main()
    assert len(asked) == 4  # the first case is not asked again
    assert "cases scored: 3 of 3" in capsys.readouterr().out


def test_a_minute_limit_is_waited_for_and_a_day_limit_is_not(monkeypatch):
    waits, answers = [], [llm.RateLimited(20), "done"]
    monkeypatch.setattr(run.time, "sleep", waits.append)

    def call():
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    assert run.patient(call) == "done" and waits == [21]
    answers.append(llm.RateLimited(5000))
    with pytest.raises(run.DayLimit):
        run.patient(call)


def test_the_judge_must_give_a_known_verdict(monkeypatch):
    monkeypatch.setattr(llm, "_ask", lambda *_: ({"verdict": "great"}, {}))
    with pytest.raises(llm.Unavailable):
        judging.judge(CASE, DRAFT, {})


def test_the_judge_is_not_the_writer():
    assert judging.MODEL.split("/")[0] != llm.WRITE_MODEL.split("/")[0]


def test_practice_labels_never_use_a_held_out_message():
    from evals.labels import SAMPLE, sample

    held_out = set((run.ROOT / "docs" / "v0" / "heldout-ids.txt").read_text(encoding="utf-8").split())
    chosen = sample()
    assert chosen == sample() and len(chosen) == sum(SAMPLE.values()) == 24
    assert len(held_out) == 50 and not held_out & {row["id"] for row in chosen}
