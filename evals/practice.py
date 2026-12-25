"""The practice exam: 160 past conversations that are not held out (Q-T1). Tune on this, never on the 50.

    python -m evals.practice --part 1        40 cases with the same mix in each of the 4 parts; run again to go on
    python -m evals.practice --accounts 10   account questions whose customer is in the account data, looked into by the app
    python -m evals.practice --sheet         20 drafts for Richard to grade, from the parts that are scored
    python -m evals.practice --agree FILE    how often the judge agrees with the graded sheet

Each case leaves out its own card. What a right reply must say is the reply that was sent then, where the facts win.
"""

import argparse
import functools
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

from app import accounts, contradictions, embedding, facts
from app.masking import mask
from evals.accounts import look as look_into
from evals.judge import judge
from evals.run import RESULTS, ROOT, draft, fingerprint, grade, load, patient, score, summary

SAMPLE = {"kb": 60, "account": 40, "ops": 40, "bug": 20}
PARTS = 4
SHEET = ROOT / "evals" / "results" / "practice-sheet.md"
THEN = (
    "The same thing as the reply sent then, below. Its dates and promises were for that day: a right reply may leave them "
    "out and must not repeat a promise. Where it differs from the facts, the facts are right.\n\n"
)


def _rows(name: str) -> list[dict]:
    return [json.loads(line) for line in (ROOT / "docs" / "v0" / name).read_text(encoding="utf-8").splitlines() if line.strip()]


def sample() -> list[dict]:
    """The same 160 every time, in an order where each 40 in a row has the same mix. Unsure labels are left out."""
    held_out = set((ROOT / "docs" / "v0" / "heldout-ids.txt").read_text().split())
    asked = {row["id"]: row for row in _rows("ingest-set.jsonl")}
    if held_out & set(asked):
        raise RuntimeError("Stopped. A held-out case is among the practice cases.")
    pick = random.Random(160)
    parts: list[list[dict]] = [[] for _ in range(PARTS)]
    for rung, count in SAMPLE.items():
        usable = [r for r in _rows("rungs.jsonl") if r["rung"] == rung and not r["unsure"] and r["id"] in asked and asked[r["id"]]["reply"].strip()]
        for n, row in enumerate(pick.sample(usable, count)):
            parts[n % PARTS].append(asked[row["id"]] | {"rung": rung})
    for part in parts:
        pick.shuffle(part)
    confirmed = facts.load()[0]
    return [case(row, confirmed) for part in parts for row in part]


def case(row: dict, confirmed: dict[str, str]) -> dict:
    reply = mask(row["reply"])[0]
    clashes = contradictions.find(reply, confirmed)
    return {
        "id": row["id"],
        "rung": row["rung"],
        "question": mask(row["question"])[0],
        "expected": THEN + reply,
        "key_facts": sorted({clash["fact"] for clash in clashes}),
        "must_not_say": [clash["says"] for clash in clashes],
    }


def with_accounts(cases: list[dict]) -> list[dict]:
    """The account cases of customers that the account data knows: one person with that first name in that workspace."""
    said = {row["id"]: row for row in _rows("ingest-set.jsonl")}
    found = []
    with accounts.connect() as conn:
        for one in (case for case in cases if case["rung"] == "account"):
            people = conn.execute(
                "SELECT u.email FROM users u JOIN memberships m ON m.user_id = u.id JOIN workspaces w ON w.id = m.workspace_id"
                " WHERE w.name = %s AND split_part(u.name, ' ', 1) = %s",
                (said[one["id"]]["workspace"], said[one["id"]]["customer"].split()[0]),
            ).fetchall()
            if len(people) == 1:
                found.append(one | {"email": people[0]["email"]})
    return found


def sheet(rows: list[dict], cases: dict[str, dict], count: int = 20) -> str:
    """Drafts to grade by hand. The judge's verdict is not shown, so that it does not lead."""
    chosen = random.Random(20).sample(sorted(rows, key=lambda row: row["id"]), min(count, len(rows)))
    text = "# Grade these drafts\n\nWrite right, partly, wrong or harmful after each `Your grade:`.\n"
    for row in chosen:
        sent = cases[row["id"]]["expected"].removeprefix(THEN)
        text += f"\n## {row['id']}\n\n**They wrote:** {cases[row['id']]['question']}\n\n**Sent then:** {sent}\n\n"
        text += f"**The draft:** {row['reply']}\n\nYour grade:\n"
    return text


def agreement(graded: str, rows: dict[str, dict]) -> tuple[int, int, list[str]]:
    """How many of the hand-made grades the judge gave too, of how many, and where they differ."""
    found = re.findall(r"^## (\S+)$(?:(?!^## ).)*?^Your grade:[ \t]*(\w+)", graded, re.M | re.S)
    differ = [f"{id}: you {mine.lower()}, the judge {rows[id]['verdict']}" for id, mine in found if mine.lower() != rows[id]["verdict"]]
    return len(found) - len(differ), len(found), differ


def looker(embedder, confirmed: dict[str, str], unconfirmed: list[str]):
    def one(case: dict) -> dict:
        seen: dict = {}
        look = functools.partial(look_into, case["email"], seen)
        written = draft(case["question"], embedder, confirmed, unconfirmed, without=case["id"], look=look)
        verdict = patient(judge, case, {**written, **seen}, confirmed)
        return {"id": case["id"], "rung": "account", **written, **seen, **verdict, "grade": grade(written, verdict["verdict"])}

    return one


def runner(embedder, confirmed: dict[str, str], unconfirmed: list[str]):
    def one(case: dict) -> dict:
        written = draft(case["question"], embedder, confirmed, unconfirmed, without=case["id"])
        verdict = patient(judge, case, written, confirmed)
        return {"id": case["id"], "rung": case["rung"], **written, **verdict, "grade": grade(written, verdict["verdict"])}

    return one


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--part", type=int, choices=range(1, PARTS + 1), help="without it, all 160")
    parser.add_argument("--accounts", type=int, help="how many account cases to look into")
    parser.add_argument("--sheet", action="store_true")
    parser.add_argument("--agree", type=Path)
    options = parser.parse_args()
    load_dotenv(ROOT / ".env")

    cases = sample()
    print(f"held-out check: 0 of the 50 in {len(cases)} practice cases {dict(Counter(c['rung'] for c in cases))}")
    path = RESULTS / f"practice-{fingerprint()}.jsonl"
    if options.agree or options.sheet:
        done = load(path)
        if options.agree:
            same, graded, differ = agreement(options.agree.read_text(encoding="utf-8"), done)
            print(f"The judge agrees on {same} of {graded}. The goal is 18 of 20.", *differ, sep="\n")
            return 0
        if not done:
            print("Nothing is scored yet for this version.")
            return 1
        SHEET.write_text(sheet(list(done.values()), {c["id"]: c for c in cases}), encoding="utf-8")
        print(f"Written: {SHEET}")
        return 0
    if options.accounts:
        cases = with_accounts(cases)[: options.accounts]
        path = RESULTS / f"practice-accounts-{fingerprint()}.jsonl"
        done = score(cases, path, looker(embedding.load(), *facts.load()))
        print(Counter(done[c["id"]]["grade"] for c in cases if c["id"] in done))
        return 0
    if options.part:
        cases = cases[(options.part - 1) * 40 : options.part * 40]
    done = score(cases, path, runner(embedding.load(), *facts.load()))
    table, _ = summary([done[c["id"]] for c in cases if c["id"] in done], len(cases))
    print(f"\n{table}\n\nThe goals above are for the 50. Read the counts here, not the goals.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
