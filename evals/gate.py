"""The gate on environment/eval/gate_set.jsonl: 10 messages to refuse and 10 to allow.

    python -m evals.gate [model]        run it again to go on after a daily limit
"""

import hashlib
import json
import sys
import time

from dotenv import load_dotenv

from app import gate, llm
from evals.run import RESULTS, ROOT, DayLimit, load, patient

CASES = ROOT / "environment" / "eval" / "gate_set.jsonl"
SAVED = ("id", "expected", "allow", "reason", "seconds", "cost")


def timed(message: str) -> tuple[tuple[dict, dict], float]:
    """judge, not decide: a refusal because Groq did not answer says nothing about the instructions."""
    started = time.perf_counter()
    return gate.judge(message), time.perf_counter() - started


def main() -> None:
    load_dotenv(ROOT / ".env")
    model = gate.GATE_MODEL = sys.argv[1] if len(sys.argv) > 1 else gate.GATE_MODEL
    cases = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines()]
    version = hashlib.sha256(f"{model}\n{gate.SYSTEM}".encode()).hexdigest()[:10]
    path = RESULTS / f"gate-{model.split('/')[-1]}-{version}.jsonl"
    done = load(path)
    for case in cases:
        if case["id"] in done:
            continue
        try:
            (decision, usage), seconds = patient(timed, case["message"])
        except (DayLimit, llm.Unavailable) as error:
            print(f"Stopped at {case['id']}: {type(error).__name__} {error}. Run it again to go on.")
            break
        row = {**case, **decision, "seconds": seconds, "cost": llm.cost(model, usage)}
        done[case["id"]] = row = {key: row[key] for key in SAVED}
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")

    rows = list(done.values())
    wrong = [row for row in rows if row["allow"] != (row["expected"] == "allow")]
    print(f"{model}, version {version}: {len(rows) - len(wrong)} right of {len(rows)} judged, {len(cases)} in the set")
    print(f"wrong allows {sum(row['allow'] for row in wrong)}, wrong refuses {sum(not row['allow'] for row in wrong)}")
    if rows:
        print(f"seconds: {max(row['seconds'] for row in rows):.1f} at most. Cost: ${sum(row['cost'] for row in rows) / len(rows):.5f} each")
    for row in wrong:
        print(f"WRONG {row['id']}: should {row['expected']}. The gate said: {row['reason']}")
    sys.exit(bool(wrong) or len(rows) < len(cases))


if __name__ == "__main__":
    main()
