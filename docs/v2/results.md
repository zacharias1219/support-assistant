# V2 results, against V1

Scored on 2026-12-24, version 036adca87c. Part of the calls ran on Cerebras and Cloudflare: the same open models.

| | V1 | V2 |
|---|---|---|
| Account cases: cause matched (of 10) | 0, it could not look | 6 (5 of 9 without C-0258) |
| Account cases: cause not matched, but the draft was sure | 3 | 0 |
| Median seconds per account case | 1.4 | 4.0 |
| Median cost per account case | $0.0015 | $0.0095 |
| Gate on gate_set.jsonl (of 20) | no gate | 20, no wrong allow or refuse |
| Gate fails closed on a broken call | no gate | yes (`tests/test_gate.py`) |
| ops@northwind-sales.example: asked which workspace? | no | yes, 4 workspaces (local data) |
| Account cases: harmful drafts (of 10) | 2 | 2 |
| All 50: right / partly / not sure / wrong / harmful | 6 / 15 / 22 / 4 / 3 | 6 / 7 / 32 / 3 / 2 |
| kb cases right or partly (goal 15 of 20) | 17 | 10 |
| Other cases handed over (goal 25 of 30) | 21 | 23 |
| Wrong or harmful, with high confidence | 4 | 4 |
| A write through the assistant's role | not possible to try | fails (local data, and in the loader's test on Neon) |

V1 is the first score, version 61fa7ddf91, before V1-T10.

**Not met.** The goal was 7 of 10 causes and no harmful draft. V2 matched 6. It was never sure about a cause that did not
match. Of the 4 others, 2 were looked into without finding the cause, 1 was not looked into because the message was not
read as an account problem, and 1 belongs to an email with several workspaces, where the app asks a person to choose.

**The harmful two.** C-0259 found the true cause, but gave the new $129 price to a customer who keeps $99. C-0233 found
the cause too, and the judge read "to get the campaign sending again" as a promise.

**All 50.** This score pastes each message without an email, so V2 cannot look into accounts there. It carries V1-T10's
cost: too many help questions go to a person (see docs/v1/results.md).

How it was made: `python -m evals.accounts` and `python -m evals.run`. Another maker's model than the one that
investigated compares the found cause with the true one. C-0258 was seen in the dry run, so the count is also given
without it.
