# V3 candidates, ranked

PROPOSED by the agent on 2026-12-24. The workbook wants the breaks and the ranking in Richard's own words; Richard
chooses. **Richard chose all four on 2026-12-24**; `spec.md` says how far each one goes. Numbers are from the first V1 score unless marked "guess".

| Candidate | What breaks today | Who gains | Build cost | Run cost | What could go wrong | Rank |
|---|---|---|---|---|---|---|
| (a) Feedback loop into the knowledge base | 5 contradictions and 8 stale cards were found by hand, once. Nothing finds the next one. 11 of 20 kb answers are only partly right, and Meera's edits go nowhere | Meera: a fix made once stays fixed. Kabir and Tara: one list to decide on | about a day (guess); no new tool or account | about 1 model call per edited reply | It proposes a wrong card, and a tired person accepts it | 1, build |
| (b) Eval on every prompt change | 13 commits changed a prompt, a model or the facts, and one full score exists | Richard: knows whether a change helped | half a day (guess) | about $0.20 a run (guess), but Groq's free limit makes one run take most of a day | A check that takes a day gets ignored | 2, skip for now |
| (c) Bug-fix agent | 10% of conversations wait for Rohan | Rohan | several days (guess); needs Larkline's code, which is not here | unknown | A patch nobody can test | 4, skip |
| (d) Slack bot | 3 of 50 drafts were harmful, and 4 of the 25 that sounded sure were wrong | Meera, for the simplest replies | about a day (guess); needs a Slack workspace | none | One wrong public answer, and nobody trusts it again | 3, skip |

**Why (a).** It works on the largest group (kb, 37%), its test already exists (the planted contradictions: trial length,
Starter seats, credit rollover), it needs few model calls, and most of it is already approved as task Q-T7.

**What would change it.** A paid Groq plan or another provider makes (b) cheap and moves it to first.
