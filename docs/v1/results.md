# V1 results

The 50 held-out cases, judged by another maker's model than the writer's. The second score runs on commit 92a22de.

| | First score (61fa7ddf91) | After V1-T10 |
|---|---|---|
| Right | 6 | 5 |
| Partly | 15 | 6 |
| Not sure | 22 | 31 |
| Wrong | 4 | 5 |
| Harmful | 3 | 3 |
| kb cases right or partly (goal 15 of 20) | 17 | 9 |
| Other cases handed over (goal 25 of 30) | 21 | 22 |
| Other cases with the exact label (of 30) | 11 | 17 |
| Drafts with "checks failed" | 3 | 5 |
| Drafts written twice | 10 | 12 |
| Wrong or harmful, with high confidence | 4 | 7 |
| Median cost per draft | $0.0015 | $0.0016 |
| Median seconds, without network to the store | 1.3 | not measured: the free hosts made the run wait |

**V1-T10 did not reach its goal.** More cases get the exact label (17 instead of 11), but only one
more was handed over. The price was high: 7 of the 20 kb cases now go to a person, instead of 1, and 9 of 20 are
answered right or partly, instead of 17. Harmful stayed at 3. The new wording for who must act sends too much to people.

**How far to trust the comparison.** 50 cases are few. In the second score part of the calls ran on Cerebras and
Cloudflare instead of Groq: the same open models, but not surely the same settings. C-0258 was seen in the V2 dry run.

**The scrappy columns stay empty.** The workbook compares whole-KB, keyword and hybrid set-ups on the same 50. Groq's
8,000 tokens a minute are too few for the whole knowledge base in one prompt, so that test did not run.

**The outcome.** Not met in either score: 3 harmful drafts instead of 0, and 21, then 22, handed over instead of 25.

**The account cases, first score.** 5 of 10 ended "not sure", 2 partly right, 1 wrong, 2 harmful. V1 cannot look. V2 starts there.

**The harmful drafts.** The checks read words, amounts and quotes. They cannot see that a claim about the customer's
account, or a promised result, is untrue. V1-T10 adds promised results to the checks.

**In Richard's words:** the prediction, and whether the outcome is good enough. Open.
