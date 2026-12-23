# V2 results, against V1

Rows marked "open" wait for Groq's daily limit, for the account data on Neon, or for V1-T9c.

| | V1 | V2 |
|---|---|---|
| Account cases: cause matched (of 10) | 0, it could not look | open |
| Account cases: cause not matched, but the draft was sure | 3 | open |
| Median seconds per account case | 1.4 | open |
| Median cost per account case | $0.0015 | open |
| Gate on gate_set.jsonl (of 20) | no gate | 20, no wrong allow or refuse |
| Gate fails closed on a broken call | no gate | yes (`tests/test_gate.py`) |
| ops@northwind-sales.example: asked which workspace? | no | yes, 4 workspaces (local data) |
| All 50 held-out | see `evals/results/` | open |
| A write through the assistant's role | not possible to try | fails (local data); on Neon open |

V1 is the first score, version 61fa7ddf91, before V1-T10.

How to fill the open rows: `python -m evals.accounts` and `python -m evals.run`. Another maker's model than the one that
investigated compares the found cause with the true one. C-0258 was seen in the dry run, so the count is also given
without it.
