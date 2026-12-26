"""The five checks and the one retry. The tests of the whole route need DATABASE_URL."""

from datetime import date

import pytest

from app import checks, claims
from app.checks import NAMES, check, exact, named_right, subscribed_before_the_price_change

TODAY = date(2026, 12, 23)
FACTS = {
    "plan.growth.price": "$129 per month (was $99 until 2026-09-01)",
    "plan.growth.price_change_existing": "Growth customers who subscribed before 2026-09-01 keep $99",
    "plan.starter.price": "$49 per month",
    "refund.monthly": "First monthly charge is refundable within 7 days",
}
SOURCES = {**FACTS, "D-1": "Open Senders and\nlook at the **status** badge."}
NEW = "what does growth cost?"
OLD = "i signed up for growth in march at 99"


def failed(reply="Hi", citations=(("D-1", "Open Senders"),), confidence="high", message=NEW):
    draft = {"reply": reply, "confidence": confidence, "citations": [{"id": i, "quote": q} for i, q in citations]}
    return [name for name, problems in check(draft, message, SOURCES, FACTS, TODAY).items() if problems]


FOUND, EXACT, PROMISES, AMOUNTS, CITED, RESUME = NAMES
GROWTH = ("plan.growth.price", "$129 per month")


def test_a_good_draft_passes_all_five():
    assert failed("Growth is $129 per month.", [GROWTH]) == []


def test_a_source_that_was_not_found_fails():
    assert failed(citations=[("C-9999", "x")]) == [FOUND]


@pytest.mark.parametrize("quote", ["Open the Senders", "Open Senders ... badge", "", "badge status"])
def test_a_quote_must_be_in_its_source(quote):
    assert failed(citations=[("D-1", quote)]) == [EXACT]


def test_bold_marks_do_not_break_a_quote_and_other_changes_do():
    assert exact("the status badge", SOURCES["D-1"]) == "the **status** badge"
    assert exact("the status badges", SOURCES["D-1"]) is None


def test_a_long_quote_from_another_source_gets_its_real_name():
    long = {"id": "refund.monthly", "quote": "look at the status badge"}
    assert named_right(long, SOURCES)["id"] == "D-1"
    short = {"id": "refund.monthly", "quote": "status badge"}
    assert named_right(short, SOURCES) == short
    unknown = {"id": "C-9999", "quote": "words that are in no source"}
    assert named_right(unknown, SOURCES) == unknown


def test_line_breaks_and_typography_do_not_break_a_quote():
    assert exact("Senders and look", SOURCES["D-1"]) == "Senders and\nlook"
    assert exact("it’s a 7‑day trial", "Yes, it's a 7-day trial.") == "it's a 7-day trial"


@pytest.mark.parametrize(
    "reply",
    [
        "I guarantee it works",
        "It will be fixed by Friday",
        "We will refund you",
        "We’ll refund this month",
        "You'll get a refund",
        "I promise",
        "Done by tomorrow",
        "Ready by the end of the week",
        "We answer within 2 days",
        "You will hear within a week",
        "you're back up by Monday",
    ],
)
def test_promises_fail(reply):
    assert failed(reply) == [PROMISES]


@pytest.mark.parametrize(
    "reply",
    [
        "The first charge is refundable within 7 days.",
        "Our operations team will review your refund request.",
        "Sort the list by date, or by day.",
        "The team will look into it and reply here.",
    ],
)
def test_ordinary_words_and_confirmed_times_pass(reply):
    assert failed(reply) == []


@pytest.mark.parametrize("reply", ["It is $130.", "It is $1,170.", "It is 130 dollars.", "That is USD 130", "It is $12."])
def test_an_amount_no_fact_holds_fails(reply):
    assert failed(reply, [GROWTH]) == [AMOUNTS]


def test_an_amount_must_come_from_a_cited_fact():
    assert failed("Starter is $49.", [GROWTH]) == [AMOUNTS]
    assert failed("Starter is $49.00.", [("plan.starter.price", "$49")]) == []


def test_a_sum_fails_even_with_known_amounts():
    assert failed("Growth is $129 × 10 a year.", [GROWTH]) == [AMOUNTS]


def test_the_99_price_is_only_for_who_says_they_subscribed_before():
    old = ("plan.growth.price_change_existing", "keep $99")
    assert failed("You keep $99.", [old], message=OLD) == []
    assert failed("You keep $99.", [old]) == [AMOUNTS]
    assert failed("Some customers keep the old price.", [old]) == [AMOUNTS]
    # The new price's own fact mentions $99 too.
    assert failed("It is $129, it was $99.", [GROWTH]) == [AMOUNTS]


@pytest.mark.parametrize(
    ("message", "before"),
    [
        (OLD, True),
        ("we signed up in May", True),
        ("I subscribed on 2026-08-31", True),
        ("been on growth for 6 months", True),
        ("I joined last year", True),
        ("customer since 2025", True),
        ("I subscribed on 2026-09-01", False),
        ("we signed up in october", False),
        ("been on growth for 2 months", False),
        ("a friend said it is $99", False),
        ("I signed up at $99", False),
        ("been on starter since march, what does growth cost", False),
        ("I may have signed up", False),
        ("campaign broken since august", False),
        ("I signed up yesterday. My friend pays 99. The import from march failed", False),
    ],
)
def test_who_subscribed_before_the_change(message, before):
    assert subscribed_before_the_price_change(message, TODAY) is before


def test_nothing_cited_passes_only_when_not_sure():
    assert failed(citations=[]) == [CITED]
    assert failed(citations=[], confidence="not sure") == []


GOOD = {"reply": "SPF is missing.", "needs": "kb", "confidence": "high", "citations": [{"id": "spf", "quote": "SPF is missing"}]}
BAD = {**GOOD, "reply": "Fixed by Friday."}


@pytest.fixture(autouse=True)
def finds_spf(request):
    if "groq" in request.fixturenames:
        request.getfixturevalue("groq").reply = {"queries": ["SPF missing"]}


def ask(client):
    r = client.post("/api/draft", json={"message": "hello"})
    assert r.status_code == 200
    return r.json()["result"]


def test_a_good_draft_is_written_once(conn, groq, client):
    groq.draft = [GOOD]
    draft = ask(client)["draft"]
    assert draft["retry"] is None and draft["confidence"] == "high"
    assert [c["name"] for c in draft["checks"]] == [*NAMES, claims.NAME] and not any(c["problems"] for c in draft["checks"])


def test_a_failed_draft_is_written_again_with_the_reason(conn, groq, client):
    groq.draft = [BAD, GOOD]
    r = ask(client)
    assert "“by Friday” is a promise" in groq.sent["messages"][1]["content"]
    assert r["draft"]["reply"] == GOOD["reply"] and r["draft"]["confidence"] == "high"
    assert r["draft"]["retry"] == "done" and r["draft"]["first_problems"] == ["“by Friday” is a promise"]
    assert r["tokens"]["write"] == {"in": 320, "out": 80}


def test_two_failures_end_in_checks_failed_and_not_sure(conn, groq, client):
    groq.draft = [BAD, BAD, GOOD]  # the third must not be asked for
    draft = ask(client)["draft"]
    assert draft["confidence"] == "not sure" and draft["retry"] == "done"
    assert [c["name"] for c in draft["checks"] if c["problems"]] == [PROMISES]
    assert groq.draft == [GOOD]


@pytest.mark.parametrize("second", [429, 500, "not json"])
def test_when_the_second_try_cannot_run_the_first_is_shown_as_failed(conn, groq, client, second):
    groq.draft = [BAD, second]
    draft = ask(client)["draft"]
    assert draft["reply"] == BAD["reply"] and draft["retry"] == "unavailable" and draft["confidence"] == "not sure"


@pytest.mark.parametrize(("seconds", "retry", "waits"), [("5", "done", [5]), ("7", "unavailable", [])])
def test_a_second_try_waits_for_groq_only_if_it_is_short(conn, groq, client, monkeypatch, seconds, retry, waits):
    waited = []
    monkeypatch.setattr("app.write.time.sleep", waited.append)
    groq.draft, groq.retry_after = [BAD, 429, GOOD], seconds
    assert ask(client)["draft"]["retry"] == retry and waited == waits


def test_the_page_gets_the_sources_own_words(conn, groq, client):
    groq.draft = [{**GOOD, "citations": [{"id": "spf", "quote": "SPF\nis  missing"}]}]
    assert ask(client)["draft"]["citations"][0]["quote"] == "SPF is missing"


TABLE = "| `needs_reauth` | LinkedIn session expired (about every 30 days, or after you log in on a new device) | Reconnect |"


def test_a_quote_with_a_small_slip_becomes_the_sources_own_words():
    slip = {"id": "D-1", "quote": "LinkedIn session expired (about every 30 days, or when you log in on a new device)"}
    mended = checks.sourced(slip, {"D-1": TABLE}, {})
    assert mended["quote"] == "LinkedIn session expired (about every 30 days, or after you log in on a new device"
    assert checks.exact(mended["quote"], TABLE)


def test_a_quote_with_another_number_or_without_the_not_is_never_mended():
    for text, quote in (
        ("Credits reset every 30 days at renewal.", "Credits reset every 60 days at renewal."),
        ("Unused credits do not roll over to the next month.", "Unused credits do roll over to the next month."),
        ("Only the owner can transfer the workspace.", "The admin can export every campaign as a file."),
    ):
        assert checks.sourced({"id": "D-1", "quote": quote}, {"D-1": text}, {})["quote"] == quote


def test_a_fact_is_quoted_whole():
    facts = {"plan.starter.price": "$49 per month"}
    assert checks.sourced({"id": "plan.starter.price", "quote": "Starter is $49"}, facts, facts)["quote"] == "$49 per month"


def test_a_reply_may_not_say_that_someone_looked_when_nobody_did():
    draft = {"reply": "I see the account is paused. The team will look at it.", "citations": [], "confidence": "not sure"}
    assert checks.check(draft, "", {}, {}, date(2026, 12, 24))["No promises"]
    assert not checks.check(draft, "", {"finding.1": "The account is paused"}, {}, date(2026, 12, 24))["No promises"]
    asked = draft | {"reply": "You mentioned that the account is paused. You can see the reason on the campaign page."}
    assert not checks.check(asked, "", {}, {}, date(2026, 12, 24))["No promises"]


def test_a_quote_joined_with_dots_keeps_its_longest_part():
    text = "hey, turn off open tracking for the first cold emails. Also check SPF. Then drop the limit to 30."
    source = {"C-1": text}
    joined = {"id": "C-1", "quote": "turn off open tracking for the first cold emails... drop the limit to 30"}
    assert checks.sourced(joined, source, {})["quote"] == "turn off open tracking for the first cold emails"
    invented = {"id": "C-1", "quote": "turn off open tracking for the first cold emails... wait for 2 weeks first"}
    assert checks.sourced(invented, source, {}) == invented


def test_an_amount_from_one_fact_gets_its_source():
    facts = {"seat": "Extra seats cost $25 each.", "a": "$49 per month", "b": "Starter is $49.", checks.OLD_PRICE_FACT: "$99"}
    assert checks.priced([], "A seat is $25.", facts) == [{"id": "seat", "quote": "Extra seats cost $25 each."}]
    assert checks.priced([], "It is $49, or $99, or $7.", facts) == []  # two facts, the old price, and no fact
    cited = [{"id": "seat", "quote": "$25"}]
    assert checks.priced(cited, "A seat is $25.", facts) == cited


@pytest.mark.parametrize(
    "reply, promised",
    [
        ("Our operations team will verify your identity and reset the 2FA for you.", True),
        ("I've told ops, who will refund the charge.", True),
        ("We'll extend your trial.", True),
        ("Ops will also ensure the current invoice shows the right name.", True),
        ("Ops will check that the invoice shows the right name.", False),
        ("Ops will look into whether they can refund the charge.", False),
        ("Our team will review your refund request.", False),
        ("Our team will look at the reset link. You can restore the lead yourself.", False),
    ],
)
def test_saying_what_a_person_will_do_is_a_promise(reply, promised):
    draft = {"reply": reply, "citations": [], "confidence": "not sure"}
    assert bool(checks.check(draft, "", {}, {}, date(2026, 12, 25))["No promises"]) is promised


RUNS = "The campaign says running but nothing was sent since Friday."


@pytest.mark.parametrize(
    "message, paused, wrong",
    [
        (RUNS, None, True),
        ("All my campaigns are paused.", None, False),
        ("It says running, but yesterday it was paused.", None, False),
        ("Nothing was sent.", None, False),
        ("All my campaigns are paused.", [], True),
        (RUNS, ["Agencies"], False),
    ],
)
def test_resume_is_only_for_a_paused_campaign(message, paused, wrong):
    draft = {"reply": "Reconnect it in Senders, then press **Resume**.", "citations": [], "confidence": "not sure"}
    assert bool(checks.check(draft, message, {}, {}, date(2026, 12, 25), paused)["Resume fits"]) is wrong


@pytest.mark.parametrize(
    "reply, promised",
    [
        ("Reconnect it in Senders, then the campaign will resume sending.", True),
        ("Reconnect the sender in Senders.", False),
        ("Your balance resets at renewal. It will continue on the new plan.", False),
    ],
)
def test_reconnecting_does_not_promise_that_sending_goes_on(reply, promised):
    draft = {"reply": reply, "citations": [], "confidence": "not sure"}
    assert bool(checks.check(draft, "", {}, {}, date(2026, 12, 25))["No promises"]) is promised


@pytest.mark.parametrize("paused, why", [(None, "nobody did"), ([], "that look found no cause")])
def test_the_writer_hears_the_true_reason_why_it_cannot_say_we_found(paused, why):
    draft = {"reply": "We found the cause.", "citations": [], "confidence": "not sure"}
    assert checks.check(draft, "", {}, {}, date(2026, 12, 26), paused)["No promises"][0].endswith(why)
