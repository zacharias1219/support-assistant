"""The Slack bot drafts for Meera, and answers nobody until the bar is met and it is turned on. Needs DATABASE_URL."""

import hashlib
import hmac
import itertools
import json
import time

import pytest

from app import bar, slack

SPF = {"reply": "SPF is missing <!channel>.", "note": "", "needs": "kb", "confidence": "high", "citations": [{"id": "spf", "quote": "SPF is missing"}]}
numbers = itertools.count()


@pytest.fixture
def bot(monkeypatch, conn, groq, client):
    """The bot turned on, with a Slack that keeps what was posted."""
    values = {"SLACK_SIGNING_SECRET": "sign", "SLACK_BOT_TOKEN": "bot", "SLACK_TEST_TEAM": "T1", "SLACK_REVIEW_CHANNEL": "Creview"}
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    groq.reply, groq.draft = {"needs": "kb", "queries": ["SPF missing"]}, SPF
    client.cookies.clear()

    class Bot:
        posted = []
        private = True

        def send(self, text="why do they bounce", team="T1", signature=None, at=None, id=None, **event):
            event = {"type": "message", "channel": "Ccustomer", "ts": "1.1", "user": "U1", "text": text, **event}
            body = json.dumps({"type": "event_callback", "team_id": team, "event_id": id or f"Ev{next(numbers)}", "event": event})
            return self.request(body, signature, at)

        def request(self, body, signature=None, at=None):
            at = str(at or int(time.time()))
            made = "v0=" + hmac.new(b"sign", f"v0:{at}:{body}".encode(), hashlib.sha256).hexdigest()
            headers = {"X-Slack-Request-Timestamp": at, "X-Slack-Signature": signature or made}
            return client.post("/slack/events", content=body, headers=headers)

        def to(self, channel):
            return [post["text"] for post in self.posted if post["channel"] == channel]

    found = Bot()
    found.posted = []

    def call(method, **values):
        if method == "conversations.info":
            return {"ok": True, "channel": {"is_private": found.private}}
        found.posted.append(values)
        return {"ok": True}

    monkeypatch.setattr(slack, "_call", call)
    return found


@pytest.fixture
def met(monkeypatch):
    monkeypatch.setattr(bar, "measure", lambda _: {"met": True})


def test_a_draft_goes_to_the_private_channel_only(bot):
    assert bot.send().json() == {"ok": True}
    [text] = bot.to("Creview")
    assert "why do they bounce" in text and "SPF is missing" in text and "Nothing was sent" in text
    assert bot.to("Ccustomer") == []


@pytest.mark.parametrize("setting", ["on", "ON ", "yes", "true", "1", "force"])
def test_while_the_bar_is_not_met_no_setting_makes_it_answer(bot, monkeypatch, setting):
    monkeypatch.setenv("SLACK_ANSWERS", setting)
    bot.send()
    assert bot.to("Ccustomer") == [] and len(bot.to("Creview")) == 1


def test_with_the_bar_met_it_still_waits_to_be_turned_on(bot, met):
    bot.send()
    assert bot.to("Ccustomer") == []


def test_met_and_turned_on_it_answers_in_the_thread(bot, met, monkeypatch):
    monkeypatch.setenv("SLACK_ANSWERS", "on")
    bot.send()
    assert bot.posted[0]["thread_ts"] == "1.1" and "The bot has sent this" in bot.to("Creview")[0]
    assert bot.to("Ccustomer") == ["SPF is missing &lt;!channel&gt;."]  # it cannot call the whole channel


@pytest.mark.parametrize("change", [{"needs": "ops"}, {"confidence": "medium"}, {"reply": "We will refund you $5 by Friday."}])
def test_a_draft_outside_the_bar_is_never_sent(bot, met, groq, monkeypatch, change):
    monkeypatch.setenv("SLACK_ANSWERS", "on")
    groq.draft = {**SPF, **change}
    bot.send()
    assert bot.to("Ccustomer") == [] and len(bot.to("Creview")) == 1


def test_nothing_is_posted_to_a_review_channel_that_others_can_read(bot, met, monkeypatch):
    monkeypatch.setenv("SLACK_ANSWERS", "on")
    bot.private = False
    bot.send()
    assert bot.to("Ccustomer") == [] and not any("SPF" in text or "bounce" in text for text in bot.to("Creview"))


@pytest.mark.parametrize(
    "event",
    [{"team": "T2"}, {"bot_id": "B1"}, {"subtype": "message_changed"}, {"channel": "Creview"}, {"type": "reaction_added"}, {"text": " "}],
)
def test_other_workspaces_bots_edits_and_the_review_channel_are_ignored(bot, event):
    assert bot.send(**event).status_code == 200
    assert bot.posted == []


def test_an_event_that_comes_twice_is_handled_once(bot):
    bot.send(id="Ev-same")
    bot.send(id="Ev-same")
    assert len(bot.posted) == 1


def test_a_reply_in_a_thread_belongs_to_the_same_conversation(bot, conn):
    bot.send()
    bot.send("still not working", ts="2.2", thread_ts="1.1")
    assert conn.execute("SELECT count(*), count(DISTINCT conversation) FROM turns").fetchone() == (2, 1)


@pytest.mark.parametrize("bad", [{"signature": "v0=wrong"}, {"signature": "é"}, {"at": 1_700_000_000}])
def test_what_slack_did_not_just_sign_is_refused(bot, bad):
    if bad.get("signature") == "é":
        bad = {"signature": "\u00e9".encode()}
    assert bot.send(**bad).status_code == 401
    assert bot.posted == []


def test_slack_can_check_the_address(bot):
    assert bot.request('{"type": "url_verification", "challenge": "c"}').json() == {"challenge": "c"}


def test_when_no_draft_can_be_made_meera_is_told(bot, groq):
    groq.draft = 500
    bot.send()
    assert "no draft" in bot.to("Creview")[0]


def test_without_its_settings_the_bot_is_off(client):
    assert client.post("/slack/events", content="{}").status_code == 404
