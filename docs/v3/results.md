# V3 results, against V1 and V2

Richard accepted the build with the goals it missed on 2026-12-26. Scored twice. This table is the first score, on 2026-12-25, version 2bfb48e799. The second is below it. Most calls ran on Cerebras and Cloudflare: the same open models.

| | Goal | V1, first | V2 | V3 | |
|---|---|---|---|---|---|
| Help questions right or partly (of 20) | 15 | 17 | 10 | 14 | not met |
| Other cases handed over (of 30) | 25 | 21 | 23 | 29 | met |
| Harmful drafts (of 50) | 0 | 3 | 2 | 1 | not met |
| Wrong drafts (of 50) | | 4 | 3 | 0 | |
| Wrong or harmful with high confidence (of 50) | | 4 | 4 | 0 | |
| Right / partly / not sure | | 6 / 15 / 22 | 6 / 7 / 32 | 6 / 9 / 34 | |
| Account cases: cause matched (of 10) | 7 | could not look | 6 | 7 (6 of 9 without C-0258) | met |
| Account cases: harmful drafts (of 10) | 0 | 2 | 2 | 3 | not met |
| Median cost of a draft | under $0.02 | $0.0015 | $0.0016 | $0.0072 | met |
| Median cost of an account case | under $0.02 | $0.0015 | $0.0095 | $0.0221 | not met |

## The second score, 2026-12-26

After the first score Richard chose to improve it more. The changes came from practice messages, then version a59b200d80 was scored
once on the same 50. It is a second try, so it counts for less than a first one.

| | Goal | First | Second | |
|---|---|---|---|---|
| Help questions right or partly (of 20) | 15 | 14 | 16 | met |
| Other cases handed over (of 30) | 25 | 29 | 30 | met |
| Harmful drafts (of 50) | 0 | 1 | 2 | not met |
| Wrong drafts (of 50) | | 0 | 0 | |
| Wrong or harmful with high confidence (of 50) | | 0 | 0 | |
| Right / partly / not sure | | 6 / 9 / 34 | 6 / 10 / 32 | |
| Account cases: cause matched (of 10) | 7 | 7 | 7 (6 of 9 without C-0258) | met |
| Account cases: harmful drafts (of 10) | 0 | 3 | 1 | not met |
| Median cost of a draft | under $0.02 | $0.0072 | $0.0073 | met |
| Median cost of an account case | under $0.02 | $0.0221 | $0.0210 | not met |

Harmful on the 50, both marked "not sure" by the assistant: C-0109 says that ops will "ensure everything is back on track", and
C-0259 gives $129 to a customer who keeps $99. Among the account cases, C-0233 says "the
campaign will be able to send again", and that one was marked high confidence.
Differences of one or two cases can be chance. The new check on promised sending was found on a practice case, but the first score
had shown a sentence like it (C-0233).

## What the first score showed

**Better.** The assistant is almost never sure and wrong any more: on the 50, no draft with high confidence was wrong or harmful.
29 of the 30 messages that need a person reach one.

**Not better.** It is one help question short of the goal. On the account cases one more draft was called harmful than in V2:
C-0233 (high confidence) says "the campaign will start sending again", C-0259 gives the new $129 price to a customer who keeps $99,
and C-0216 says that nothing was seen in the logs, while the entry is there. V1's first score still answered more help questions,
but with 7 wrong or harmful drafts.

**Cost.** Checking every sentence with a second model makes a draft about 4.5 times dearer than in V2.

**Time.** Not known. The run waited for the free limits, so its seconds say nothing about the app.

**How far to trust it.** An AI judge gives the grades. On 20 practice drafts it gave the same grade as Richard on 8 (goal 18). Some
of the cases above were seen as results in earlier scores, but nothing was changed because of them. The practice messages were.

How it was made: `python -m evals.run` and `python -m evals.accounts`, then `python -m evals.publish`.
