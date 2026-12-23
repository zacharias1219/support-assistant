"""Load the knowledge base. Run by hand: python -m app.ingest

Replaces every stored card in one transaction, so a failure leaves the old cards in place.
"""

import json
from pathlib import Path

from dotenv import load_dotenv

from app import db, embedding
from app.masking import mask

ROOT = Path(__file__).parent.parent
CARDS = ROOT / "kb" / "cards.jsonl"
HELDOUT_IDS = ROOT / "docs" / "v0" / "heldout-ids.txt"
CONVERSATIONS = ROOT / "docs" / "v0" / "conversations.jsonl"

TABLE = f"""
CREATE TABLE IF NOT EXISTS cards (
    id text PRIMARY KEY,
    kind text NOT NULL,
    source text NOT NULL,
    date date,
    text text NOT NULL,
    embedding vector({embedding.DIMENSION}) NOT NULL
)
"""


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def heldout() -> tuple[set[str], set[str]]:
    """The ids and links of the held-out conversations. Nothing else about them is used."""
    ids = set(HELDOUT_IDS.read_text().split())
    links = {c["link"] for c in read_jsonl(CONVERSATIONS) if c["id"] in ids}
    if not ids or len(links) != len(ids):
        raise RuntimeError("The held-out list is empty or does not match the conversations")
    return ids, links


def overlap(cards: list[dict], ids: set[str], links: set[str]) -> list[str]:
    return [c["id"] for c in cards if c["id"] in ids or c["source"] in links]


def ingest(cards: list[dict], conn, model) -> int:
    found = overlap(cards, *heldout())
    print(f"held-out check: {len(found)} overlap in {len(cards)} cards")
    if found:
        raise SystemExit(f"Stopped, nothing stored. Held-out: {', '.join(found)}")

    fresh = [c for c in cards if not c["stale"]]
    print(f"left out: {len(cards) - len(fresh)} cards with outdated facts")

    rows, emails, phones = [], 0, 0
    for card in fresh:
        text, e, p = mask(card["text"])
        emails, phones = emails + e, phones + p
        rows.append((card["id"], card["kind"], card["source"], card["date"], text))
    print(f"masked now: {emails} emails, {phones} phones")

    vectors = list(model.passage_embed([row[4] for row in rows]))
    with conn.transaction(), conn.cursor() as cur:
        cur.execute(TABLE)
        cur.execute("CREATE INDEX IF NOT EXISTS cards_text ON cards USING bm25(text) WITH (text_config='english')")
        cur.execute("DELETE FROM cards")
        cur.executemany(
            "INSERT INTO cards (id, kind, source, date, text, embedding) VALUES (%s, %s, %s, %s, %s, %s)",
            [(*row, vector) for row, vector in zip(rows, vectors, strict=True)],
        )
    print(f"stored: {len(rows)} cards")
    return len(rows)


if __name__ == "__main__":
    load_dotenv(ROOT / ".env")
    db.create_extensions()
    with db.connect() as conn:
        ingest(read_jsonl(CARDS), conn, embedding.load())
