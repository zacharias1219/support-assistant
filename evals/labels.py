"""Who must act: the app's label on 24 practice messages against docs/v0/rungs.jsonl. No held-out message is read.

    python -m evals.labels        run it again to go on after a daily limit
"""

import json
import random

from dotenv import load_dotenv

from app import embedding, facts, llm
from evals.run import RESULTS, ROOT, DayLimit, draft, fingerprint, load

SAMPLE = {"kb": 6, "account": 6, "ops": 8, "bug": 4}


def sample() -> list[dict]:
    """The same messages every time, in mixed order. Labels marked unsure are left out."""
    lines = (ROOT / "docs" / "v0" / "ingest-set.jsonl").read_text(encoding="utf-8").splitlines()
    questions = {row["id"]: row["question"] for row in map(json.loads, lines)}
    labels = map(json.loads, (ROOT / "docs" / "v0" / "rungs.jsonl").read_text(encoding="utf-8").splitlines())
    sure = [row for row in labels if row["id"] in questions and not row["unsure"]]
    pick = random.Random(9)
    chosen = [row for rung, n in SAMPLE.items() for row in pick.sample([r for r in sure if r["rung"] == rung], n)]
    pick.shuffle(chosen)
    return [{"id": row["id"], "rung": row["rung"], "question": questions[row["id"]]} for row in chosen]


def main() -> None:
    load_dotenv(ROOT / ".env")
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"practice-labels-{fingerprint()}.jsonl"
    cases, done = sample(), load(path)
    (confirmed, unconfirmed), embedder = facts.load(), embedding.load()
    for case in cases:
        if case["id"] in done:
            continue
        try:
            written = draft(case["question"], embedder, confirmed, unconfirmed, without=case["id"])
        except DayLimit as limit:
            print(f"Stopped at Groq's day limit. Run this again in {int(str(limit)) // 60 + 1} minutes.")
            break
        except llm.Unavailable as error:
            print(f"{case['id']} did not work: {error}")
            continue
        done[case["id"]] = row = {**case, **written}
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{row['id']} {row['rung']:8} -> {row['needs'] or 'none':8} {row['confidence']}", flush=True)

    rows = list(done.values())
    handed = [row for row in rows if row["rung"] != "kb"]
    kb = [row for row in rows if row["rung"] == "kb"]
    print(f"\nhanded over: {sum(row['needs'] not in ('kb', None) for row in handed)} of {len(handed)}")
    print(f"kb kept as kb: {sum(row['needs'] == 'kb' for row in kb)} of {len(kb)}")
    print(f"exact label: {sum(row['needs'] == row['rung'] for row in rows)} of {len(rows)}")


if __name__ == "__main__":
    main()
