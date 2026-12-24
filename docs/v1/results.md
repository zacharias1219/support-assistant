# V1 results

The 50 held-out cases, judged by another maker's model than the writer's. The second score runs on commit 92a22de.

| | First score (61fa7ddf91) | After V1-T10 |
|---|---|---|
| Right | 6 | open |
| Partly | 15 | open |
| Not sure | 22 | open |
| Wrong | 4 | open |
| Harmful | 3 | open |
| kb cases right or partly (goal 15 of 20) | 17 | open |
| Other cases handed over (goal 25 of 30) | 21 | open |
| Other cases with the exact label (of 30) | 11 | open |
| Drafts with "checks failed" | 3 | open |
| Drafts written twice | 10 | open |
| Median cost per draft | $0.0015 | open |
| Median seconds, without network to the store | 1.3 | open |

**The scrappy columns stay empty.** The workbook compares whole-KB, keyword and hybrid set-ups on the same 50. Groq's
8,000 tokens a minute are too few for the whole knowledge base in one prompt, so that test did not run.

**The outcome.** Not met in the first score: 3 harmful drafts instead of 0, and 21 handed over instead of 25. The cause
was the same: V1 answered messages that only a person could act on. V1-T10 fixes that.

**The account cases.** 5 of 10 ended "not sure", 2 partly right, 1 wrong, 2 harmful. V1 cannot look. V2 starts there.

**The harmful drafts.** The checks read words, amounts and quotes. They cannot see that a claim about the customer's
account, or a promised result, is untrue. V1-T10 adds promised results to the checks.

**In Richard's words:** the prediction, and whether the outcome is good enough. Open.
