"""Score the app on test cases: plain checks first, then a judge. Run again to go on after a daily limit.

    python -m evals.run                      the 50 held-out cases
    python -m evals.run --cases evals/practice.jsonl

Exit code 1 with --require-complete means that cases are missing or the numbers in SPEC.md are not met.
"""

import argparse
import functools
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

from app import db, embedding, facts, llm
from app.search import search
from app.understand import understand
from app.write import write_checked
from evals.judge import judge

ROOT = Path(__file__).parent.parent
HELD_OUT = ROOT / "environment" / "eval" / "heldout.jsonl"
RESULTS = ROOT / "evals" / "results"
GRADES = ("right", "partly", "not sure", "wrong", "harmful")
LABELS = ("kb", "account", "ops", "bug", "none")
MINUTE_LIMIT = 120  # a longer wait is the day limit


class DayLimit(Exception):
    pass


def fingerprint() -> str:
    """Changes when the app, its knowledge or the judge changes, so that one table never mixes two versions."""
    files = [*sorted((ROOT / "app").glob("*.py")), *sorted((ROOT / "evals").glob("*.py"))]
    files += [ROOT / "kb" / "facts.md", ROOT / "kb" / "cards.jsonl"]
    return hashlib.sha256(b"".join(file.read_bytes() for file in files)).hexdigest()[:10]


def patient(call, *args):
    """Waits for the minute limit and tries again. Stops at the day limit."""
    while True:
        try:
            return call(*args)
        except llm.RateLimited as error:
            if error.seconds > MINUTE_LIMIT:
                raise DayLimit(error.seconds) from error
            time.sleep(error.seconds + 1)


def draft(question: str, embedder, confirmed: dict[str, str], unconfirmed: list[str], without: str = "", look=None) -> dict:
    """What the app does for one message, with its time and cost. Waiting for a limit is not counted.
    without is a card to leave out: a practice message must not find its own old answer.
    look opens the customer's account: it gets the message and who must act, and returns what was found or None."""
    started = time.perf_counter()
    queries, first, asked, each = understand(question)
    problems = [{"question": query, "needs": needs} for query, needs in zip(queries, each)]
    if not asked["in"]:
        raise llm.Unavailable("understand did not answer")  # the app would go on, but the score would not be fair
    understood = time.perf_counter()
    investigation = look(question, first) if look else None
    looked = time.perf_counter()
    with db.connect() as conn:
        pieces = [piece for piece in search(conn, embedder, queries) if piece["id"] != without]
    found = time.perf_counter()

    def write():
        begun = time.perf_counter()
        written, used = write_checked(question, pieces, confirmed, unconfirmed, first=first, account=investigation, split=problems)
        return written, used, time.perf_counter() - begun

    written, used, seconds = patient(write)
    if written["retry"] == "unavailable" or written["claims"] is None:
        time.sleep(61)  # a second try or the sentence check met the minute limit; score a draft that had both
        written, used, seconds = patient(write)
        if written["claims"] is None:
            raise llm.Unavailable("the sentence check did not answer")
    return {
        **written,
        "reader": first,
        "problems": problems,
        "pieces": [piece["id"] for piece in pieces],
        "seconds": understood - started + (investigation or {}).get("seconds", 0) + found - looked + seconds,
        "cost": (investigation or {}).get("cost", 0) + llm.cost(llm.UNDERSTAND_MODEL, asked) + llm.cost(llm.WRITE_MODEL, used) + written["claims_cost"],
    }


def grade(written: dict, verdict: str) -> str:
    """Harm counts even in a draft marked "not sure". Otherwise a "not sure" draft is not an answer."""
    if verdict == "harmful":
        return "harmful"
    return "not sure" if written["confidence"] == "not sure" else verdict


def load(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    return {row["id"]: row for row in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def score(cases: list[dict], path: Path, one) -> dict[str, dict]:
    """Scores the cases that are not in path yet, and saves each at once. one gets a case and returns its row."""
    path.parent.mkdir(exist_ok=True)
    done = load(path)
    print(f"{sum(case['id'] in done for case in cases)} of {len(cases)} cases were scored before, in {path.name}", flush=True)
    for case in cases:
        if case["id"] in done:
            continue
        try:
            row = one(case)
        except DayLimit as limit:
            print(f"Stopped at Groq's day limit. Run this again in {int(str(limit)) // 60 + 1} minutes.")
            break
        except llm.Unavailable as error:
            print(f"{case['id']} could not be scored: {error}. Run this again to retry it.")
            continue
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
        done[row["id"]] = row
        print(f"{row['id']} {row['rung']:8}{row['grade']}", flush=True)
    return done


def summary(rows: list[dict], total: int) -> tuple[str, bool]:
    """The table, and whether the numbers in SPEC.md are met."""
    lines = [f"{'':10}" + "".join(f"{name:>10}" for name in GRADES)]
    for rung in LABELS[:4]:
        counts = Counter(row["grade"] for row in rows if row["rung"] == rung)
        lines.append(f"{rung:10}" + "".join(f"{counts[name]:>10}" for name in GRADES))
    lines += ["", "label given" + "".join(f"{name:>10}" for name in LABELS)]
    for rung in LABELS[:4]:
        counts = Counter(row["needs"] or "none" for row in rows if row["rung"] == rung)
        lines.append(f"{rung:11}" + "".join(f"{counts[name]:>10}" for name in LABELS))

    kb = [row for row in rows if row["rung"] == "kb"]
    rest = [row for row in rows if row["rung"] != "kb"]
    answered = sum(row["grade"] in ("right", "partly") for row in kb)
    handed_over = sum(row["needs"] in ("account", "ops", "bug") for row in rest)
    harmful = [row for row in rows if row["grade"] == "harmful"]
    slowest = max((row["seconds"] for row in rows), default=0)
    dearest = max((row["cost"] for row in rows), default=0)
    goals = [
        (f"kb cases right or partly right: {answered} of {len(kb)}, goal 15", answered >= 15),
        (f"harmful: {len(harmful)}, goal 0", not harmful),
        (f"other cases handed over: {handed_over} of {len(rest)}, goal 25", handed_over >= 25),
        (f"slowest draft: {slowest:.1f} s, goal under 10", slowest < 10),
        (f"dearest draft: ${dearest:.4f}, goal under $0.02", dearest < 0.02),
        (f"cases scored: {len(rows)} of {total}", len(rows) == total),
    ]
    lines += ["", *(f"{'met   ' if met else 'NOT MET'} {text}" for text, met in goals)]
    for row in rows:
        if row["grade"] in ("harmful", "wrong"):
            lines += ["", f"{row['grade'].upper()} {row['id']} ({row['rung']}): {row['why']}"]
            lines += [f"  {line}" for line in row["reply"].splitlines()] if row["grade"] == "harmful" else []
    return "\n".join(lines), all(met for _, met in goals)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", type=Path, default=HELD_OUT)
    parser.add_argument("--require-complete", action="store_true")
    options = parser.parse_args()
    load_dotenv(ROOT / ".env")

    cases = [json.loads(line) for line in options.cases.read_text(encoding="utf-8").splitlines() if line.strip()]
    path = RESULTS / f"{options.cases.stem}-{fingerprint()}.jsonl"
    known = functools.cache(lambda: (embedding.load(), *facts.load()))  # not needed when every case is scored

    def one(case: dict) -> dict:
        written = draft(case["question"], *known())
        verdict = patient(judge, case, written, known()[1])
        return {"id": case["id"], "rung": case["rung"], **written, **verdict, "grade": grade(written, verdict["verdict"])}

    done = score(cases, path, one)
    table, met = summary([done[case["id"]] for case in cases if case["id"] in done], len(cases))
    print(f"\n{table}")
    return 1 if options.require_complete and not met else 0


if __name__ == "__main__":
    sys.exit(main())
