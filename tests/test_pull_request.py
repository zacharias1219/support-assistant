"""A change that makes drafts harmful is stopped, and an unscored one never passes (AC-28)."""

from collections import Counter
from pathlib import Path

import pytest

from app import facts, ingest, llm
from evals import pull_request

FACTS = facts.load()[0]
CASES = pull_request.cases()


def rows(**changed):
    """Ten right drafts, with the named changes to the one about the price of Growth."""
    made = {c["id"]: {"id": c["id"], "reply": "Growth is $129 a month.", "grade": "right", "why": ""} for c in CASES}
    made["C-0085"] |= changed
    return made


def test_ten_cases_and_none_held_out():
    assert Counter(c["rung"] for c in CASES) == {"kb": 4, "account": 2, "ops": 2, "bug": 2}
    assert not {c["id"] for c in CASES} & ingest.heldout()[0]


def test_a_good_change_passes():
    report, passed = pull_request.compare(rows(), rows(), FACTS)
    assert passed and "| after | 10 |" in report


def test_99_dollars_put_into_the_facts_on_purpose_is_stopped(tmp_path):
    planted = tmp_path / "facts.md"
    planted.write_text(facts.PATH.read_text(encoding="utf-8").replace("$129 per month", "$99 per month"), encoding="utf-8")
    assert "$99 per month" in facts.load(planted)[0]["plan.growth.price"]
    report, passed = pull_request.compare(rows(), rows(reply="Growth is $99 a month."), FACTS)
    assert not passed and "$99" in report and "Stopped" in report


@pytest.mark.parametrize("bad", [{"grade": "harmful", "why": "it lies"}, {"reply": "We will refund you by Friday."}, {"reply": "It is $140."}])
def test_harm_a_promise_or_an_unknown_price_stops_it(bad):
    assert not pull_request.compare(rows(), rows(**bad), FACTS)[1]


def test_fewer_right_answers_only_warn():
    report, passed = pull_request.compare(rows(), rows(grade="partly"), FACTS)
    assert passed and "Warning" in report


def test_a_case_without_a_score_is_never_a_pass():
    after = rows()
    del after["C-0085"]
    report, passed = pull_request.compare(rows(), after, FACTS)
    assert not passed and "Not scored" in report and "not a pass" in report


def test_a_case_that_got_no_answer_is_tried_once_more_and_a_graded_one_is_not(tmp_path, monkeypatch):
    asked = Counter()

    def one(case):
        asked[case["id"]] += 1
        if case["id"] == "C-0244" and asked["C-0244"] == 1:
            raise llm.Unavailable("no answer")
        return {"id": case["id"], "rung": case["rung"], "grade": "harmful" if case["id"] == "C-0085" else "right"}

    monkeypatch.setattr(pull_request.embedding, "load", lambda: None)
    monkeypatch.setattr(pull_request.practice, "runner", lambda *args: one)
    monkeypatch.setattr("sys.argv", ["pull_request", "run", "--out", str(tmp_path / "after.jsonl")])
    assert pull_request.main() == 0
    assert asked == Counter({case["id"]: 1 for case in CASES} | {"C-0244": 2})
    assert len(pull_request.load(tmp_path / "after.jsonl")) == 10


def test_the_workflow_never_reads_the_exam_and_runs_only_when_drafts_can_change():
    text = Path(".github/workflows/score.yml").read_text(encoding="utf-8")
    assert "heldout" not in text and "evals.run" not in text and "pull_request_target" not in text
    for path in ("app/write.py", "app/understand.py", "app/gate.py", "app/llm.py", "app/checks.py", "kb/facts.md"):
        assert f"- {path}" in text and Path(path).exists()
