"""Places where a text says something else than a confirmed fact (FR-43). Plain code, for prices, trial days, seats and
credits. The facts win; a person decides what happens to the text."""

import json
import re
from pathlib import Path

import psycopg

from app import checks

LEFT_OUT = Path(__file__).parent.parent / "kb" / "left-out.json"  # cards that were never stored, for the page

PLANS = ("starter", "growth", "agency")
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
PRICE = re.compile(r"\b(starter|growth|agency)\b(?: plan)?(?: is| costs?| at| for|:| -|,| \()*\s*(?:now |only |still )?\$(\d+)", re.I)
SEATS = re.compile(r"\b(starter|growth|agency)\b(?: plan)?(?: has| comes with| includes| gives you|:| is| \()*\s*(?:only )?(\d+) seats?\b", re.I)
TRIAL = re.compile(
    r"\b(\d+)[- ]days?\b(?: free)? trial\b|\btrial\b(?: period)?(?: is| lasts?| runs?| of| for|:)*\s*(?:for )?(\d+) days?\b", re.I
)
ROLLS = re.compile(r"\b(?:roll(?:s|ed)?|carr(?:y|ies)|carried)[ -]?over\b", re.I)
NOT = re.compile(r"\b(?:no|not|never|don'?t|doesn'?t|won'?t|cannot|can'?t|without)\b", re.I)
PAST = re.compile(r"\b(?:was|were|used to|old|until|before)\b", re.I)


def _first(pattern: str, text: str) -> str | None:
    found = re.search(pattern, text)
    return found[1] if found else None


def find(text: str, facts: dict[str, str]) -> list[dict]:
    """Each sentence that disagrees with a fact, with the fact's name and value."""
    found = []

    def clash(key: str, sentence: str):
        found.append({"fact": key, "value": facts[key], "says": sentence.strip()})

    for sentence in SENTENCE.split(text):
        words = re.sub(r"[*_`]", "", checks.plain(sentence)).strip()
        if words.endswith("?") or words.startswith("Q: "):
            continue  # a question claims nothing
        for pattern, kind, number in ((PRICE, "price", r"\$(\d+)"), (SEATS, "seats", r"(\d+) seats")):
            for plan, said in pattern.findall(words):
                key = f"plan.{plan.lower()}.{kind}"
                right = _first(number, facts.get(key, ""))
                if right and said != right and not PAST.search(words):
                    clash(key, sentence)
        days = _first(r"(\d+) days", facts.get("trial.length_days", ""))
        said = {a or b for a, b in TRIAL.findall(words)}
        if days and said and days not in said and not PAST.search(words):
            clash("trial.length_days", sentence)
        rolls = ROLLS.search(words)
        if "credits.rollover" in facts and rolls and "credit" in text.lower() and not NOT.search(words[: rolls.start()]):
            clash("credits.rollover", sentence)
    return found


def search(conn: psycopg.Connection, facts: dict[str, str]) -> list[dict]:
    """The contradictions in every stored card and in the cards that were left out, the stored ones first."""
    rows = conn.execute("SELECT id, source, text FROM cards ORDER BY id").fetchall()
    cards = [{"id": id, "source": source, "text": text, "used": True} for id, source, text in rows]
    cards += [{**card, "used": False} for card in json.loads(LEFT_OUT.read_text(encoding="utf-8"))]
    return [
        {"card": card["id"], "source": card["source"], "used": card["used"], **clash}
        for card in cards
        for clash in find(card["text"], facts)
    ]
