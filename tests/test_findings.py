"""What was found reaches the draft with its evidence, and only when it was really read. Needs DATABASE_URL."""

import pytest

from app import accounts, checks

SAYS = "The campaign paused on 2026-11-03 because its LinkedIn sender needs a new login."
EVIDENCE = {"campaigns:cmp_1": {"id": "cmp_1", "status": "paused"}}


def finding(text=SAYS, about="asked", evidence=("campaigns:cmp_1",), problems=()):
    return {"text": text, "about": about, "evidence": list(evidence), "problems": list(problems)}


@pytest.fixture
def looked(monkeypatch, groq):
    """What the investigation says, for the next draft."""
    found = {"now": "2026-11-30", "findings": [finding()], "unknown": "", "stopped": None, "paused": [], "evidence": EVIDENCE, "cost": 0.004}
    groq.reply = {"needs": "account", "queries": ["SPF missing"]}
    groq.draft = {
        "reply": "Your campaign paused because its LinkedIn sender needs a new login.",
        "needs": "account",
        "confidence": "high",
        "citations": [{"id": "finding.1", "quote": "LinkedIn sender needs a new login"}],
    }
    workspace = {"id": "ws_1", "name": "Quillpath", "plan": "growth"}
    monkeypatch.setattr(accounts, "check", lambda *_: {"status": "found", "workspace": workspace, "investigation": found})
    return found


def ask(client):
    return client.post("/api/draft", json={"message": "why did it stop", "email": "a@b.example"}).json()["result"]


def verdicts(result):
    return {check["name"]: check["problems"] for check in result["draft"]["checks"]}


def test_the_draft_says_what_was_found_and_cites_it(conn, groq, client, looked):
    result = ask(client)
    told = groq.sent["messages"][1]["content"]
    assert SAYS in told and "finding.1" in told and "2026-11-30" in told
    assert (result["draft"]["needs"], result["draft"]["confidence"]) == ("account", "high")
    assert len(result["draft"]["checks"]) == 7 and not any(verdicts(result).values())
    assert result["account"]["investigation"]["evidence"] == EVIDENCE
    assert result["cost"] > 0.004


def test_a_finding_with_invented_evidence_fails_and_never_reaches_the_writer(conn, groq, client, looked):
    looked["findings"] = [finding(problems=["“logs:999” was not read in this account"])]
    result = ask(client)
    assert SAYS not in groq.sent["messages"][1]["content"]
    assert verdicts(result)[checks.FINDINGS] == ["“logs:999” was not read in this account"]
    assert result["draft"]["confidence"] == "not sure"


def test_a_quote_that_no_finding_says_fails(conn, groq, client, looked):
    groq.draft["citations"] = [{"id": "finding.1", "quote": "someone changed the password"}]
    assert verdicts(ask(client))["Quotes are exact"]


def test_an_account_answer_is_never_filed_as_a_help_page_answer(conn, groq, client, looked):
    groq.draft["needs"] = "kb"
    assert ask(client)["draft"]["needs"] == "account"


def test_a_look_that_was_cut_short_is_not_sure(conn, groq, client, looked):
    looked["stopped"] = "8 lookups"
    assert ask(client)["draft"]["confidence"] == "not sure"
    assert "cut short" in groq.sent["messages"][1]["content"]


def test_when_no_cause_was_found_the_writer_hears_it(conn, groq, client, looked):
    looked["findings"], looked["unknown"] = [], "why the import was empty"
    groq.draft["citations"] = []
    ask(client)
    told = groq.sent["messages"][1]["content"]
    assert "was not found" in told and "why the import was empty" in told


def test_a_promise_about_a_finding_still_fails(conn, groq, client, looked):
    groq.draft["reply"] = "It paused, and we will fix it by Friday."
    assert verdicts(ask(client))["No promises"]


@pytest.mark.parametrize(
    ("evidence", "wrong"), [(["logs:1"], 0), ([], 1), (["logs:2"], 1), (["logs:1", "events:7", "senders:x"], 2)]
)
def test_every_source_must_have_been_read(evidence, wrong):
    assert len(checks.unsupported(evidence, {"logs:1": {}})) == wrong


@pytest.mark.parametrize("paused, told", [([], "do not tell them to press Resume"), (["Agencies"], 'only for these')])
def test_resume_is_only_for_a_campaign_that_is_paused(conn, groq, client, looked, paused, told):
    looked["paused"] = paused
    ask(client)
    sent = groq.sent["messages"][1]["content"]
    assert told in sent and all(name in sent for name in paused)
