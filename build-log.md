# Build log
Template: Decision, Why, I rejected, Still unsure. Entries marked PROPOSED were written by the agent
and wait for Richard.

## 2026-12-23 · V0 · parsing
Decision:      PROPOSED. Keep the normalised file as docs/v0/conversations.jsonl.
Why:           my parser matched 300 of 300 threads and every message count, but only 213 of 300 "solved" values.
I rejected:    keeping the parser's own question and reply fields; its replies often picked a sign-off line.
Still unsure:  nothing.

## 2026-12-23 · V0 · rung split
Decision:      kb 37%, account 20%, bug 10%, ops 33%. Agreement with the key: not scored yet.
Why:           112, 59, 30 and 99 of 300.
I rejected:    a paid labelling model; the agent labelled them directly.
Still unsure:  19 labels, most of them between kb and ops.

## 2026-12-23 · V0 · first rung
Decision:      PROPOSED. V1 covers kb, V2 adds account.
Why:           kb plus account is 57%, and kb is the biggest and cheapest share.
I rejected:    bug fixes first: 10%, and the riskiest.
Still unsure:  Richard's outcome sentence and the number that would change this choice.

## 2026-12-23 · V0 · facts
Decision:      PROPOSED. Five contradictions resolved in kb/facts.md, 9 rows left unconfirmed.
Why:           the sheet, the current docs and the announcements agree with each other.
I rejected:    the older threads, docs/old-pricing.md and two stale doc lines.
Still unsure:  the owner of the sheet.
