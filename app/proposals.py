"""Meera's edits become proposals for the knowledge base. A person accepts each one; nothing gets in by itself (FR-39 to FR-42)."""

import logging
import re
from difflib import SequenceMatcher
from hashlib import sha256
from pathlib import Path
from uuid import UUID

import psycopg

from app import checks, contradictions, conversations
from app.masking import masked

log = logging.getLogger("uvicorn.error")

HELD_OUT = Path(__file__).parent.parent / "docs" / "v0" / "heldout-questions.sha256"
SMALL = 3  # an edit that changes this many words or fewer teaches nothing, unless it changes a number

TABLE = """
CREATE TABLE IF NOT EXISTS proposals (
    turn uuid PRIMARY KEY REFERENCES turns (id) ON DELETE CASCADE,
    created timestamptz NOT NULL DEFAULT now(),
    kind text NOT NULL,
    question text NOT NULL,
    draft text NOT NULL,
    sent text,
    reason text NOT NULL,
    warnings text[] NOT NULL,
    state text NOT NULL DEFAULT 'waiting'
)"""

GREETING = re.compile(r"^\s*(?:hi|hello|hey|dear|good (?:morning|afternoon))\b[^,.!?\n]{0,30}[,.!?\n]\s*", re.I)
SIGN_OFF = re.compile(r"\n\s*(?:best|thanks|thank you|cheers|kind regards|regards|warmly)\b[^.!?]{0,40}\s*$", re.I)
SENTENCE = re.compile(r"[^.!?\n]*(?:[.!?](?=\s|$)|\n|$)|[^\n]")


def body(text: str) -> str:
    """The reply without its greeting and sign-off."""
    return SIGN_OFF.sub("", GREETING.sub("", text)).strip()


def taught(draft: str, sent: str) -> bool:
    """Whether the edit changed what the reply says, not only how it opens or a comma."""
    before, after = (re.findall(r"[\w$.%]*\w", checks.plain(body(text)).lower()) for text in (draft, sent))
    changed = 0
    for kind, a, b, c, d in SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        if kind != "equal":
            if any(char.isdigit() for word in [*before[a:b], *after[c:d]] for char in word):
                return True
            changed += max(b - a, d - c)
    return changed > SMALL


def fingerprint(question: str) -> str:
    return sha256(" ".join(re.findall(r"\w+", question.lower())).encode()).hexdigest()


def held_out(question: str) -> bool:
    """Whether this is one of the 50 exam questions. The file holds fingerprints, not the questions."""
    return fingerprint(question) in HELD_OUT.read_text().split()


def without_promises(text: str) -> tuple[str, list[str]]:
    """The text without the sentences that promise something, and those sentences."""
    kept, cut = [], []
    for sentence in SENTENCE.findall(text):
        promise = checks.PROMISES.search(checks.plain(sentence)) or checks.WITHIN.search(checks.plain(sentence))
        (cut if promise else kept).append(sentence)
    return "".join(kept).strip(), [sentence.strip() for sentence in cut]


def warn(text: str, facts: dict[str, str]) -> list[str]:
    """What disagrees with the confirmed facts. The facts win, so a person must look."""
    clashes = contradictions.find(text, facts)
    if clashes:
        return [f"contradicts the fact sheet: “{c['says']}”, but {c['fact']} is “{c['value']}”" for c in clashes]
    known = checks.amounts(" ".join(value for key, value in facts.items() if key != checks.OLD_PRICE_FACT))
    known -= {checks.OLD_PRICE}
    return [f"${amount:g} is in no confirmed fact, or is an old price" for amount in sorted(checks.amounts(text) - known)]


def make(conn: psycopg.Connection, turn: UUID, facts: dict[str, str]) -> None:
    """Turn the feedback on this draft into a proposal, or take a waiting one back when there is nothing to learn."""
    conn.execute(conversations.TABLE)
    conn.execute(TABLE)
    question, result, rating, reason, sent = conn.execute(
        "SELECT message, result, rating, reason, sent FROM turns WHERE id = %s", (turn,)
    ).fetchone()
    draft = result["draft"]
    warnings = []
    kind = None
    if held_out(question):
        kind = None
    elif sent and taught(draft["reply"], sent):
        # Only a help question can teach the knowledge base. An account's answer is true for one customer.
        kind = "card" if draft["needs"] == "kb" else "case"
        sent, promises = without_promises(body(sent))
        warnings = [f"a promise was cut: “{promise}”" for promise in promises] + warn(sent, facts)
        kind = kind if sent else None
    elif rating == "bad" and reason:
        kind = "case"
    if not kind:
        conn.execute("DELETE FROM proposals WHERE turn = %s AND state = 'waiting'", (turn,))
        return
    conn.execute(
        "INSERT INTO proposals (turn, kind, question, draft, sent, reason, warnings) VALUES (%s, %s, %s, %s, %s, %s, %s)"
        " ON CONFLICT (turn) DO UPDATE SET kind = excluded.kind, draft = excluded.draft, sent = excluded.sent,"
        " reason = excluded.reason, warnings = excluded.warnings WHERE proposals.state = 'waiting'",
        (turn, kind, question, draft["reply"], sent, reason or "", masked(warnings)),
    )


def latest(conn: psycopg.Connection) -> list[dict]:
    """The proposals that wait, oldest first, then the 20 decided last."""
    conn.execute(conversations.TABLE)
    conn.execute(TABLE)
    fields = ("turn", "created", "kind", "question", "draft", "sent", "reason", "warnings", "state")
    rows = conn.execute(
        f"""
        (SELECT {", ".join(fields)} FROM proposals WHERE state = 'waiting' ORDER BY created LIMIT 100)
        UNION ALL
        (SELECT {", ".join(fields)} FROM proposals WHERE state <> 'waiting' ORDER BY created DESC LIMIT 20)"""
    ).fetchall()
    return [dict(zip(fields, row)) for row in rows]


def decide(conn: psycopg.Connection, model, turn: UUID, state: str) -> bool:
    """Accept, reject, or put back to waiting. Only an accepted card is in the knowledge base."""
    conn.execute(conversations.TABLE)
    conn.execute(TABLE)
    card = f"M-{turn}"
    with conn.transaction():
        found = conn.execute(
            "UPDATE proposals SET state = %s WHERE turn = %s RETURNING kind, question, sent, created::date", (state, turn)
        ).fetchone()
        if not found:
            return False
        kind, question, sent, day = found
        conn.execute("DELETE FROM cards WHERE id = %s", (card,))
        if state == "accepted" and kind == "card":
            overlap = held_out(question)
            log.info("held-out check: %d overlap in 1 card", overlap)
            if overlap:
                raise RuntimeError("Stopped, nothing stored. This is a held-out question.")
            text = f"Q: {question}\nA: {sent}"
            conn.execute(
                "INSERT INTO cards (id, kind, source, date, text, embedding) VALUES (%s, 'conversation', 'Meera', %s, %s, %s)",
                (card, day, masked(text), list(model.passage_embed([masked(text)]))[0]),
            )
    return True
