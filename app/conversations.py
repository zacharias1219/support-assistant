"""What was asked, drafted and rated. Kept apart from the cards: nothing here ever enters the knowledge base."""

from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb

from app.masking import masked

TABLE = """
CREATE TABLE IF NOT EXISTS turns (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation uuid NOT NULL,
    created timestamptz NOT NULL DEFAULT clock_timestamp(),
    message text NOT NULL,
    result jsonb NOT NULL,
    trace text,
    rating text,
    reason text,
    sent text
)"""

FINISHED = """
CREATE TABLE IF NOT EXISTS finished (
    conversation uuid PRIMARY KEY,
    at timestamptz NOT NULL DEFAULT now()
)"""

HISTORY = 5  # earlier turns the models see
CLIP = 1000  # characters of each earlier text, because Groq allows 8,000 tokens a minute


def save(conn: psycopg.Connection, conversation: UUID, message: str, result: dict, trace: str | None) -> UUID:
    """Store one message with its draft, without emails and phone numbers. Returns the turn's id.
    A new message opens a finished conversation again."""
    conn.execute(TABLE)
    conn.execute(FINISHED)
    conn.execute("DELETE FROM finished WHERE conversation = %s", (conversation,))
    return conn.execute(
        "INSERT INTO turns (conversation, message, result, trace) VALUES (%s, %s, %s, %s) RETURNING id",
        (conversation, masked(message), Jsonb(masked(result)), trace),
    ).fetchone()[0]


def history(conn: psycopg.Connection, conversation: UUID) -> list[dict]:
    """The latest earlier turns, oldest first: what the customer wrote and what Meera sent, or else the draft."""
    conn.execute(TABLE)
    rows = conn.execute(
        "SELECT message, coalesce(sent, result->'draft'->>'reply') FROM turns WHERE conversation = %s"
        " ORDER BY created DESC LIMIT %s",
        (conversation, HISTORY),
    ).fetchall()
    return [{"customer": message[:CLIP], "reply": reply[:CLIP]} for message, reply in reversed(rows)]


def latest(conn: psycopg.Connection) -> list[dict]:
    """The 100 open conversations and the 20 finished ones used last, each named by its first message, with what the
    desk needs to sort it."""
    conn.execute(TABLE)
    conn.execute(FINISHED)
    rows = conn.execute(
        """
        SELECT * FROM (
            SELECT c.*, f.at AS finished, row_number() OVER (PARTITION BY f.at IS NULL ORDER BY c.updated DESC) AS place
            FROM (
                SELECT conversation, (array_agg(left(message, 80) ORDER BY created))[1] AS title, max(created) AS updated,
                    (array_agg(result ORDER BY created DESC))[1] AS result
                FROM turns GROUP BY conversation
            ) c LEFT JOIN finished f USING (conversation)
        ) listed WHERE place <= CASE WHEN finished IS NULL THEN 100 ELSE 20 END ORDER BY updated DESC"""
    ).fetchall()
    return [
        {
            "id": id,
            "title": title,
            "updated": updated,
            "finished": finished,
            "workspace": ((result.get("account") or {}).get("workspace") or {}).get("name"),
            "needs": result["draft"]["needs"],
            "confidence": result["draft"]["confidence"],
            "failed": any(check["problems"] for check in result["draft"]["checks"]),
        }
        for id, title, updated, result, finished, _ in rows
    ]


def finish(conn: psycopg.Connection, conversation: UUID, finished: bool) -> bool:
    """Take a conversation off the desk, or put it back. False when there is no such conversation."""
    conn.execute(TABLE)
    conn.execute(FINISHED)
    if not conn.execute("SELECT 1 FROM turns WHERE conversation = %s LIMIT 1", (conversation,)).fetchone():
        return False
    if finished:
        conn.execute("INSERT INTO finished (conversation) VALUES (%s) ON CONFLICT DO NOTHING", (conversation,))
    else:
        conn.execute("DELETE FROM finished WHERE conversation = %s", (conversation,))
    return True


def turns(conn: psycopg.Connection, conversation: UUID) -> list[dict]:
    conn.execute(TABLE)
    rows = conn.execute(
        "SELECT id, message, result, rating, reason, sent FROM turns WHERE conversation = %s ORDER BY created",
        (conversation,),
    ).fetchall()
    return [
        {"id": id, "message": message, "result": result, "feedback": rating and {"rating": rating, "reason": reason, "sent": sent}}
        for id, message, result, rating, reason, sent in rows
    ]


def rate(conn: psycopg.Connection, turn: UUID, rating: str, reason: str, sent: str | None) -> tuple[str | None] | None:
    """Store the feedback on a draft, over any earlier one. Returns its trace, or None when there is no such draft."""
    conn.execute(TABLE)
    return conn.execute(
        "UPDATE turns SET rating = %s, reason = %s, sent = %s WHERE id = %s RETURNING trace",
        (rating, masked(reason), masked(sent), turn),
    ).fetchone()
