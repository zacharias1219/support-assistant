# V1: proposed answers to the twenty questions

Drafted by the agent from the workbook's defaults and the V0 numbers. **Adopted by Richard on 2026-12-23** by
choosing "Adopt your proposed answers" on a card in the project thread. They are not words Richard typed.
Richard corrects any that are wrong. The spec cites them as A1 to A20, plus "Outcome" and "My thought".

**Outcome.** When Meera pastes a kb question, she gets a cited draft in under 10 seconds, for under $0.02.
On the 50 held-out cases: at least 15 of about 20 kb cases right or partly right, 0 harmful, and at least
25 of the other 30 labelled account, ops or bug instead of answered.

**My thought.** It must never state a wrong price or make a promise. "Not sure" is fine.

| # | Question | Proposed answer |
|---|---|---|
| 1 | Who opens it? | Meera, right after a customer message she cannot answer herself. |
| 2 | Vague message | A small fast model rewrites it into search words first. |
| 3 | Follow-up message | That step also sees the earlier messages of the same conversation. |
| 4 | Two problems in one message | Two queries, one draft that answers both or says who handles the second. About 1 in 6 messages are like this. |
| 5 | Which past conversations go in? | Solved kb ones with a real reply: 67 of the 250. |
| 6 | What is one card? | One question with its reply, or one section of a help page, plus id, source and date. |
| 7 | docs/old-pricing.md | Out. The fact sheet answers prices. |
| 8 | Old promises | The card may stay; a check stops the promise being copied. |
| 9 | Masking | Before storing cards and before traces. |
| 10 | New help pages | Re-run the ingest by hand. No auto-sync in V1. |
| 11 | Which search? | Both: exact words and meaning, merged. |
| 12 | How many pieces? | 8. |
| 13 | Prices and policies | From confirmed rows of kb/facts.md, in every prompt. |
| 14 | What is in the draft? | Reply, note for Meera, label, confidence, citations with exact quotes. |
| 15 | When "not sure"? | Nothing found answers it, the fact is unconfirmed, or a person must act (refund, plan change). |
| 16 | Plain-code checks | Citations retrieved, quotes exact, no promise words, amounts in facts, at least one citation. |
| 17 | A check fails | Retry once with the reason, then show "checks failed" and "not sure". |
| 18 | Meera's edits | Stored and tied to the trace. Never added to the knowledge base by themselves. |
| 19 | Budget | 10 seconds, $0.02. Writing takes most of it. |
| 20 | What we watch | Every stage with time, tokens, cost and cards found. Never an email or phone number. |

**The $99 trap.** Check 4 passes "$99", because a confirmed row contains it. Proposed extra rule: a price must
come from the fact the reply cites, and the old-customer fact may be cited only when the customer says they
subscribed before 2026-09-01. That rule also starts to run out now, because renewals after 2026-12-01 move
to $129.

**Promise words, from Meera's real replies.** guarantee, guaranteed, by Friday (any weekday), by tomorrow,
within N days (unless a confirmed fact says it), we will refund, will be fixed by, I promise, you're back up by.
