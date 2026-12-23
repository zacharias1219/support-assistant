# Quality plan: eight tasks after V1's second score

**Approved by Richard on 2026-12-23 (19:56 UTC)** in another thread, by choosing "Approve, stay on Groq only". The full
plan is [this document](https://claude.ai/artifact/55FY5skjkwrBrn4ysMzY95). These tasks change `app/` and `evals/`, so
none starts before V1-T9c has its second score.

| # | Task | Done when |
|---|---|---|
| 1 | Practice exam of 160 past conversations: 60 kb, 40 account, 40 ops, 20 bug | The judge agrees with Richard on 18 of 20 drafts, and none of the 50 test ids is in it |
| 2 | Fast search: same region, open connection, one trip | Search under 0.3 s on 20 live drafts |
| 3 | Sort the partly right answers by cause, and fix the largest cause | 70% of practice kb cases fully right |
| 4 | Sentence check, and confidence that follows from it | 0 harmful and 0 wrong high-confidence practice drafts; at most 5% of good drafts stopped |
| 5 | Split a message into its problems, one label each | 85% of practice cases go to the right team |
| 6 | Handover summary and three states: ready, check this, needs a person | Every handed-over draft names who, why and what is missing |
| 7 | Compare drafts with sent replies, and propose new cases | A pasted reply makes a proposal that waits for approval |
| 8 | Final score on the 50 test cases | The targets below, reported whether met or not |

**Targets on the 50:** 14 of 20 kb answers fully right and 19 right or partly right, 0 harmful, 0 wrong at high
confidence, 27 of 30 handed over, 43 of 50 to the right team, under 1% unsupported sentences, under 2 s typical and
3.5 s for 95%, under $0.005 a draft.

**Changes to SPEC.md when the plan is reopened:** these targets; the sentence check, a model call inside the app, which
the non-goals rule out today.

**To settle when planning**

- Groq's limits: tune on a fixed slice of about 40 cases a day, and run all 160 before the final score.
- Requests to the 120b model for one message grow to three or four with the gate, the draft, the sentence check and a
  retry. That leaves 25 to 33 messages a day, unless some move to another model.
- Task 7 is the workbook's V3 candidate (a), the feedback loop. Richard still chooses V3 with V2's numbers.
