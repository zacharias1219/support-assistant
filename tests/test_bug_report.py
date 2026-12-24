"""The report for Rohan names only log lines that exist (AC-29). Needs DATABASE_URL."""

import re

import pytest

from app import accounts, bug_report, handover

HERE = "ws_086"
DRAFT = {"reply": "We will look.", "note": "", "missing": "", "needs": "bug", "confidence": "not sure"}


@pytest.fixture
def data(write):
    """The same made-up error three times here and once elsewhere, and a different one elsewhere."""
    write("2026-11-20T08:00:00Z", "upload failed", "error", "api", error="E1")
    write("2026-11-21T08:00:00Z", "upload failed", "error", "api", workspace_id="ws_001", error="E1")
    write("2026-11-22T08:00:00Z", "upload failed", "error", "api", workspace_id="ws_002", error="E2")
    write("2026-11-23T08:00:00Z", "upload failed", "error", "api", error="E1")
    write("2026-11-24T08:00:00Z", "upload failed", "error", "api", error="E1")
    with accounts.connect() as conn:
        yield conn


def account(data, findings=()):
    line = data.execute("SELECT id, line FROM logs WHERE level = 'error' ORDER BY id DESC LIMIT 1").fetchone()
    source = f"logs:{line['id']}"
    finding = {"text": "Something failed.", "about": "asked", "evidence": [source], "problems": []}
    looked = {"now": "2026-11-30", "unknown": "", "stopped": None, "evidence": {source: line["line"]}}
    looked["findings"] = [finding, *findings]
    looked["errors"] = bug_report.problems(data, HERE, looked)
    return {"status": "found", "workspace": {"id": HERE, "name": "W"}, "investigation": looked}


def test_every_line_it_names_exists_and_is_theirs(data):
    named = [int(n) for n in re.findall(r"logs:(\d+)", bug_report.write("It broke", account(data)))]
    rows = data.execute("SELECT id, workspace_id FROM logs WHERE id = ANY(%s)", (named,)).fetchall()
    assert len(set(named)) == len(rows) == 2 and {row["workspace_id"] for row in rows} == {HERE}


def test_since_when_and_how_many_have_the_same(data):
    [problem] = account(data)["investigation"]["errors"]
    assert problem["since"].startswith("2026-11-20T08:00") and problem["workspaces"] == 2
    report = bug_report.write("It broke", account(data))
    assert "api error: upload failed, E1" in report and "Workspaces with the same line: 2." in report
    assert "ws_001" not in report


def test_a_finding_with_invented_evidence_is_left_out(data):
    invented = {"text": "Invented.", "about": "other", "evidence": ["logs:999999999"], "problems": ["not read"]}
    report = bug_report.write("It broke", account(data, [invented]))
    assert "Invented" not in report and "999999999" not in report


def test_it_says_what_is_unknown_and_proposes_no_patch(data):
    assert "Nobody has read the code" in bug_report.write("It broke", account(data))


def test_only_a_bug_gets_a_report(data):
    found = account(data)
    assert "What the customer sees" in handover.summary(DRAFT, found, "It broke")["report"]
    assert handover.summary({**DRAFT, "needs": "ops"}, found, "It broke")["report"] is None
    assert handover.summary(DRAFT, {"status": "no email"}, "It broke")["report"] is None
