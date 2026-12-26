"""A Slack bot for one test workspace (FR-47). It drafts, and puts the draft in a private channel for Meera. It answers in
the customer's channel only when the bar in app/bar.py is met and a person has turned answering on."""

import hashlib
import hmac
import logging
import os
import time
from uuid import UUID, uuid5

import httpx
import psycopg

from app import bar

log = logging.getLogger("uvicorn.error")

API = "https://slack.com/api/"
OLDEST = 300  # seconds; an older request may be a replay
NAMES = ("SLACK_SIGNING_SECRET", "SLACK_BOT_TOKEN", "SLACK_TEST_TEAM", "SLACK_REVIEW_CHANNEL")
THREADS = UUID("6f3f1f0e-6f0b-4c53-9d5a-3a6f2b1c7d10")  # so that a Slack thread always gives the same conversation

SEEN = "CREATE TABLE IF NOT EXISTS slack_events (id text PRIMARY KEY, at timestamptz NOT NULL DEFAULT now())"


class Refused(Exception):
    """Slack said no. Its text is Slack's error code, never a message or a key."""


def settings() -> dict[str, str] | None:
    """The four settings, or None when the bot is off."""
    found = {name: os.environ.get(name, "").strip() for name in NAMES}
    return found if all(found.values()) else None


def genuine(secret: str, timestamp: str, signature: str, body: bytes, now: float) -> bool:
    """Whether Slack signed this request, in the last five minutes."""
    if not (timestamp.isascii() and timestamp.isdigit()) or abs(now - int(timestamp)) > OLDEST:
        return False
    made = hmac.new(secret.encode(), b"v0:" + timestamp.encode() + b":" + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"v0={made}".encode(), signature.encode())


def wanted(envelope: dict, config: dict) -> dict | None:
    """The customer's message in this event, or None. Other workspaces, bots, edits and the review channel are ignored."""
    event = envelope.get("event") or {}
    if envelope.get("team_id") != config["SLACK_TEST_TEAM"] or event.get("type") != "message":
        return None
    if event.get("subtype") or event.get("bot_id") or event.get("channel") == config["SLACK_REVIEW_CHANNEL"]:
        return None
    text = event.get("text")
    if not isinstance(text, str) or not text.strip():
        return None
    thread = event.get("thread_ts") or event["ts"]
    return {"channel": event["channel"], "thread": thread, "text": text, "conversation": uuid5(THREADS, f"{event['channel']}/{thread}")}


def first_time(conn: psycopg.Connection, event_id: str) -> bool:
    """Slack sends an event again when an answer was slow. Each one is handled once."""
    conn.execute(SEEN)
    return conn.execute("INSERT INTO slack_events (id) VALUES (%s) ON CONFLICT DO NOTHING RETURNING id", (event_id,)).fetchone() is not None


def _call(method: str, **values) -> dict:
    headers = {"Authorization": f"Bearer {os.environ['SLACK_BOT_TOKEN']}"}
    try:
        if method == "conversations.info":  # a reading method: it takes no JSON
            answer = httpx.get(API + method, params=values, headers=headers, timeout=10).json()
        else:
            answer = httpx.post(API + method, json=values, headers=headers, timeout=10).json()
    except (httpx.HTTPError, ValueError) as error:
        raise Refused(type(error).__name__) from None
    if not answer.get("ok"):
        raise Refused(str(answer.get("error")))
    return answer


def may_answer(measured: dict, result: dict) -> bool:
    """All three: the bar is met, a person turned it on, and this draft is of the kind the bar is about."""
    on = os.environ.get("SLACK_ANSWERS", "").strip().lower() == "on"
    return on and measured["met"] and bar.may_answer_alone(result["draft"], result["gate"])


def plain(text: str) -> str:
    """Slack reads these three characters as links and mentions, such as <!channel>."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def for_review(message: dict, result: dict, answered: bool) -> str:
    draft, handover = result["draft"], result.get("handover")
    problems = [problem for check in draft["checks"] for problem in check["problems"]]
    lines = [f"*They wrote*\n{plain(message['text'])}", f"*Draft* ({draft['needs'] or 'unclear'}, {draft['confidence']})\n{plain(draft['reply'])}"]
    if problems:
        lines.append("*Checks failed*\n" + "\n".join(f"• {plain(problem)}" for problem in problems))
    if handover:
        lines.append(f"*For {plain(handover['who'])}*\n{plain(handover['why'])}\nStill missing: {plain('; '.join(handover['missing']))}")
    lines.append("The bot has sent this." if answered else "Nothing was sent. Copy it from the desk when it is right.")
    return "\n\n".join(lines)


def deliver(config: dict, message: dict, result: dict, measured: dict) -> None:
    """To the customer only when it may, and always to the private channel."""
    room = _call("conversations.info", channel=config["SLACK_REVIEW_CHANNEL"])["channel"]
    if not room.get("is_private"):
        raise Refused("the review channel is not private")
    answer = may_answer(measured, result)
    if answer:
        _call("chat.postMessage", channel=message["channel"], thread_ts=message["thread"], text=plain(result["draft"]["reply"]))
    _call("chat.postMessage", channel=config["SLACK_REVIEW_CHANNEL"], text=for_review(message, result, answer), unfurl_links=False)


def failed(config: dict, why: str) -> None:
    """Tell Meera that a message has no draft. When Slack is down too, only the log knows."""
    try:
        _call("chat.postMessage", channel=config["SLACK_REVIEW_CHANNEL"], text=f"A message has no draft: {plain(why)}")
    except Refused as error:
        log.error("slack unavailable: %s", error)


def now() -> float:
    return time.time()
