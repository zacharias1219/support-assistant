"""Every sentence of a draft has a source, or the draft is flagged (FR-32). Needs DATABASE_URL."""

import pytest

from app import claims, llm

BAD = {"verdict": "unsupported", "source": None, "why": "no source gives 48 hours"}
TWO = "Hi Lars!\nSPF is missing. It takes 48 hours."


def ask(client):
    return client.post("/api/draft", json={"message": "550 SPF"}).json()["result"]


@pytest.fixture
def spf(groq):
    groq.reply = {"needs": "kb", "queries": ["SPF missing"]}
    groq.draft = {**groq.draft, "reply": TWO}
    return groq


def test_the_code_cuts_the_sentences():
    assert claims.sentences(TWO) == ["Hi Lars!", "SPF is missing.", "It takes 48 hours."]
    assert len(claims.sentences("Growth costs $129.50 a month, see Settings > Billing.")) == 1


def test_a_supported_draft_keeps_its_confidence_and_names_each_source(conn, spf, client):
    draft = ask(client)["draft"]
    assert draft["confidence"] == "high" and len(draft["claims"]) == 3 and all(c["source"] for c in draft["claims"])
    assert spf.claims_sent["customer"] == "550 SPF" and "spf" in spf.claims_sent["sources"]


def test_an_unsupported_sentence_is_written_again_once(conn, spf, client):
    spf.claims = [[{}, {}, BAD], [{}, {}, {}]]
    draft = ask(client)["draft"]
    assert draft["retry"] == "done" and draft["confidence"] == "high"
    assert "48 hours" in draft["first_problems"][0] and "48 hours" in spf.sent["messages"][1]["content"]


def test_still_unsupported_it_is_flagged_and_never_sure(conn, spf, client):
    spf.claims = [{}, {}, BAD]
    draft = ask(client)["draft"]
    assert draft["confidence"] == "not sure"
    assert {c["name"]: c["problems"] for c in draft["checks"]}[claims.NAME] == [draft["claims"][2]["problem"]]


@pytest.mark.parametrize(
    "answer", [{"verdict": "promise"}, {"verdict": "fine"}, {"source": "invented"}, {"source": None}, {"verdict": None}]
)
def test_promises_invented_sources_and_unknown_verdicts_are_problems(conn, spf, client, answer):
    spf.claims = [answer]
    assert ask(client)["draft"]["confidence"] == "not sure"


def test_the_words_to_highlight_come_from_the_source():
    source = "The trial is 7 days. No card is needed to start. Ask ops for more."
    assert claims.nearest("You need no card for the trial start.", source) == "No card is needed to start."
    assert claims.nearest("Growth is $129.", "$129 per month") == "$129 per month"


def test_a_greeting_needs_no_source(conn, spf, client):
    spf.claims = [{"verdict": "no claim", "source": None}]
    draft = ask(client)["draft"]
    assert draft["confidence"] == "high" and draft["claims"][0]["source"] is None


@pytest.mark.parametrize("answer", [500, [{"n": 7}]])
def test_when_it_cannot_run_the_draft_is_shown_and_not_sure(conn, spf, client, answer):
    spf.claims = answer
    draft = ask(client)["draft"]
    assert draft["reply"] == TWO and draft["claims"] is None
    assert draft["confidence"] == "not sure" and draft["retry"] is None


def test_what_it_costs_is_counted(conn, spf, client):
    result = ask(client)
    assert result["draft"]["claims_cost"] > 0 and result["cost"] > result["draft"]["claims_cost"]


@pytest.mark.parametrize("trouble", [llm.RateLimited(30), llm.Unavailable("HTTP 400")])
def test_when_the_first_model_fails_the_spare_one_checks(monkeypatch, trouble):
    asked = []

    def answer(name, model, *_):
        asked.append(model)
        if model == claims.MODEL:
            raise trouble
        return {"sentences": [{"n": 1, "verdict": "supported", "source": "a"}]}, {"in": 1000, "out": 100}

    monkeypatch.setattr(llm, "complete_json", answer)
    found, cost = claims.check("It is so.", "is it?", {"a": "It is so."})
    assert asked == [claims.MODEL, claims.SPARE] and found[0]["source"] == "a"
    assert cost == pytest.approx(llm.cost(claims.SPARE, {"in": 1000, "out": 100}))


def claim(text, promise=False):
    return {"text": text, "promise": promise, "source": None, "quote": None, "problem": "promises something" if promise else None}


def test_a_promise_that_is_still_there_is_taken_out(conn, spf, client):
    spf.claims = [{}, {}, {"verdict": "promise", "why": "a date"}]
    draft = ask(client)["draft"]
    assert draft["reply"] == "Hi Lars!\nSPF is missing." and len(draft["claims"]) == 2
    failed = {c["name"]: c["problems"] for c in draft["checks"]}[claims.NAME]
    assert "48 hours" in failed[0] and failed[0].endswith("It was taken out.") and draft["confidence"] == "not sure"


def test_when_a_person_must_act_the_promise_becomes_one_plain_sentence():
    reply = "Sorry!\n\nWe will refund you. It arrives on Friday. Credits do not roll over."
    said = [claim("Sorry!"), claim("We will refund you.", True), claim("It arrives on Friday.", True), claim("Credits do not roll over.")]
    left, kept = claims.without_promises(reply, said, a_person_acts=True)
    assert left == f"Sorry!\n\n{claims.SAFE} Credits do not roll over."
    assert [c["text"] for c in kept] == ["Sorry!", claims.SAFE, "Credits do not roll over."]
    assert claims.without_promises("We will refund you.", [claim("We will refund you.", True)], a_person_acts=False)[0] == claims.SAFE
