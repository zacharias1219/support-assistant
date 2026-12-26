"""Counts the separate problems in docs/v0/problems.jsonl. The rule is in docs/v0/problems-rule.md.

    python docs/v0/count_problems.py
"""
import json
from collections import Counter
from pathlib import Path

rows = [json.loads(line) for line in (Path(__file__).parent / "problems.jsonl").read_text(encoding="utf-8").splitlines()]


def report(name: str, rows: list[dict]) -> None:
    problems = [p for r in rows for p in r["problems"]]
    several = [r for r in rows if len(r["problems"]) > 1]
    print(f"{name}: {len(rows)} conversations, {len(problems)} problems")
    print(f"  with several problems: {len(several)} ({len(several) / len(rows):.1%})")
    print(f"  problems per conversation: {dict(sorted(Counter(len(r['problems']) for r in rows).items()))}")
    for label, n in Counter(p["label"] for p in problems).most_common():
        print(f"  {label:8} {n} ({n / len(problems):.1%})")
    finer = sum(r["finer_extra"] for r in rows)
    split = sum(len(r["problems"]) > 1 or r["finer_extra"] > 0 for r in rows)
    print(f"  finer count: {len(problems) + finer} problems, several in {split} ({split / len(rows):.1%})")


report("all", rows)
report("not held out", [r for r in rows if not r["held_out"]])
report("held out", [r for r in rows if r["held_out"]])
