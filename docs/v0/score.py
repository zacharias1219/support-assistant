"""Step 11. Richard runs this himself; the agent never does. Prints totals only.

    python docs/v0/score.py docs/v0/rungs.jsonl <path to the answer key> <id field> <rung field>

Ids line up directly: rungs.jsonl uses the ids of environment/conversations.jsonl.
"""
import json, sys
from collections import Counter

mine_path, key_path, id_field, rung_field = sys.argv[1:5]
RUNGS = ["kb", "account", "bug", "ops"]
mine = {r["id"]: r["rung"] for r in map(json.loads, open(mine_path, encoding="utf-8"))}
table, skipped, unmatched = Counter(), 0, 0
for line in open(key_path, encoding="utf-8"):
    try:
        row = json.loads(line)
        cid, true = row[id_field], row[rung_field]
    except (ValueError, KeyError, TypeError):
        skipped += 1
        continue
    if true not in RUNGS:
        skipped += 1
    elif cid not in mine:
        unmatched += 1
    else:
        table[true, mine[cid]] += 1
total = sum(table.values())
right = sum(table[r, r] for r in RUNGS)
print(f"compared {total}, unexpected lines {skipped}, ids not matched {unmatched}")
if total:
    print(f"overall agreement {right}/{total} = {right / total:.1%}")
    for r in RUNGS:
        n = sum(table[r, m] for m in RUNGS)
        print(f"  {r:8} {table[r, r]}/{n}" + (f" = {table[r, r] / n:.1%}" if n else ""))
    print("true \\ mine " + "".join(f"{m:>9}" for m in RUNGS))
    for t in RUNGS:
        print(f"{t:11} " + "".join(f"{table[t, m]:9}" for m in RUNGS))
