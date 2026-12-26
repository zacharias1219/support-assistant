"""Writes app/scores.json, which the Results page shows, from the saved scoring runs. Run it after each final score:
python -m evals.publish"""

import json
import statistics

from evals import run

OUT = run.ROOT / "app" / "scores.json"
RUNS = [  # what the page calls it, when it was scored, and the version in the file names
    ("Version 1, first score", "2026-12-23", "61fa7ddf91"),
    ("Version 1, after a fix", "2026-12-24", "afcfa5b631"),
    ("Version 2", "2026-12-24", "036adca87c"),
    ("Version 3, first score", "2026-12-25", "2bfb48e799"),
    ("Version 3, after more practice", "2026-12-26", "a59b200d80"),
]


def measure(version: str) -> dict:
    """Time is left out: some runs waited for the free limits, so their seconds say nothing about the app."""
    results = run.ROOT / "evals" / "results"
    rows = list(run.load(results / f"heldout-{version}.jsonl").values())
    causes = list(run.load(results / f"accounts-{version}.jsonl").values())
    kb = [row for row in rows if row["rung"] == "kb"]
    rest = [row for row in rows if row["rung"] != "kb"]
    return {
        "cases": len(rows),
        "grades": {name: sum(row["grade"] == name for row in rows) for name in run.GRADES},
        "answered": [sum(row["grade"] in ("right", "partly") for row in kb), len(kb)],
        "handed_over": [sum(row["needs"] in ("account", "ops", "bug") for row in rest), len(rest)],
        "causes": [sum(row["match"] == "yes" for row in causes), len(causes)] if causes else None,
        "cost": round(statistics.median(row["cost"] for row in rows), 4),
    }


def scores() -> list[dict]:
    return [{"name": name, "date": date, "version": version, **measure(version)} for name, date, version in RUNS]


if __name__ == "__main__":
    OUT.write_text(json.dumps(scores(), indent=1) + "\n", encoding="utf-8")
    print(f"wrote {len(RUNS)} scores to {OUT.relative_to(run.ROOT)}")
