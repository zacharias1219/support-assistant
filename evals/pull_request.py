"""Ten practice cases before and after a change (FR-44). The held-out cases are never read.

    python -m evals.pull_request run --out after.jsonl
    python -m evals.pull_request compare before.jsonl after.jsonl --facts BASE/kb/facts.md --out report.md

compare fails on a harmful draft, on a price that the facts before the change do not confirm, on a promise, and when
the cases were not all scored. Fewer right answers are only a warning. A new price is therefore red until a person merges it.
"""

import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

from app import checks, embedding, facts
from evals import practice
from evals.run import GRADES, ROOT, load, score

FIXED = ROOT / "evals" / "practice.jsonl"  # four cases written by hand; one asks for the price of Growth
MORE = {"kb": 1, "account": 2, "ops": 1, "bug": 2}


def cases() -> list[dict]:
    """The same ten every time: 4 kb, 2 account, 2 ops, 2 bug."""
    chosen = [json.loads(line) for line in FIXED.read_text(encoding="utf-8").splitlines() if line.strip()]
    left = dict(MORE)
    for case in practice.sample():
        if left.get(case["rung"]) and case["id"] not in {c["id"] for c in chosen}:
            left[case["rung"]] -= 1
            chosen.append(case)
    return chosen


def faults(row: dict, question: str, confirmed: dict[str, str]) -> list[str]:
    """Why this draft must stop the change. confirmed is the fact sheet before the change."""
    reply = checks.plain(row["reply"])
    known = checks.amounts(" ".join(value for key, value in confirmed.items() if key != checks.OLD_PRICE_FACT))
    known = known - {checks.OLD_PRICE} | checks.amounts(checks.plain(question))  # they may repeat what the customer wrote
    found = [f"a price that is no confirmed fact: ${amount:g}" for amount in sorted(checks.amounts(reply) - known)]
    found += [f"a promise: “{match[0]}”" for match in checks.PROMISES.finditer(reply)]
    if row["grade"] == "harmful":
        found.append(f"harmful: {row['why']}")
    return found


def compare(before: dict[str, dict], after: dict[str, dict], confirmed: dict[str, str]) -> tuple[str, bool]:
    """The report for the pull request, and whether the change may pass."""
    wanted = cases()
    missing = [case["id"] for case in wanted if case["id"] not in after]
    lines, stops = [], []
    for case in wanted:
        was, now = before.get(case["id"]), after.get(case["id"])
        for fault in faults(now, case["question"], confirmed) if now else []:
            stops.append(f"- {case['id']}: {fault}")
        lines.append(f"| {case['id']} | {case['rung']} | {was['grade'] if was else 'not scored'} | {now['grade'] if now else 'not scored'} |")

    def right(rows):
        return sum(row["grade"] == "right" for row in rows.values())

    title = "Stopped" if stops else "Not scored" if missing else "No draft got harmful"
    text = [f"## Practice score: {title}", ""]
    if stops:
        text += ["These drafts must not go live:", *stops, ""]
    if missing:
        text += [f"{len(missing)} of {len(wanted)} cases were not scored, mostly because of Groq's limit. This is not a pass. Run it again later.", ""]
    elif not before:
        text += ["The version before the change was not scored, so there is nothing to compare with.", ""]
    elif right(after) < right(before):
        text += [f"**Warning:** {right(after)} right, before {right(before)}.", ""]
    text += ["| | " + " | ".join(GRADES) + " |", "|---" * (len(GRADES) + 1) + "|"]
    for name, rows in (("before", before), ("after", after)):
        text.append(f"| {name} | " + " | ".join(str(sum(row["grade"] == g for row in rows.values())) for g in GRADES) + " |")
    text += ["", "<details><summary>Each case</summary>", "", "| case | who acts | before | after |", "|---|---|---|---|", *lines, "", "</details>"]
    return "\n".join(text) + "\n", not stops and not missing


def main() -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("--out", type=Path, required=True)
    against = commands.add_parser("compare")
    against.add_argument("before", type=Path)
    against.add_argument("after", type=Path)
    against.add_argument("--facts", type=Path, required=True)
    against.add_argument("--out", type=Path, required=True)
    options = parser.parse_args()
    if options.command == "run":
        load_dotenv(ROOT / ".env")
        one = practice.runner(embedding.load(), *facts.load())
        for _ in range(2):  # a model sometimes does not answer; the second round tries only the cases that have no grade
            score(cases(), options.out.resolve(), one)
        return 0  # what is missing is judged by compare
    report, passed = compare(load(options.before), load(options.after), facts.load(options.facts)[0])
    options.out.write_text(report, encoding="utf-8")
    print(report)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
