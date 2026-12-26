# What to send for review (step 71)

| Item | Where | State |
|---|---|---|
| Live URL | https://support-assistant-production-cae5fbce.up.railway.app | Send the passcode in a private message only |
| Build log | `build-log.md` | ready |
| Data report | `docs/v0/data-report.md` | ready |
| All results | `docs/results-all.md` | ready |
| Own answers | `answers.md` | drafted by the agent, adopted by Richard |
| Break report | `docs/v2/break-report.md` | see that file for what is open |
| What V3 leaves out | `docs/v3/why-i-skipped.md` | ready |
| How version 2 could fail | `docs/v3/break-list.md` | ready |
| Pull requests | https://github.com/zacharias1219/support-assistant/pulls | pull request 1 holds versions 0 to 3, not one per task |
| Agent transcripts | `transcripts/agent/` | missing; the sessions are in the project's threads, and only Richard can export them |

**Before sending:** search every file and transcript for keys and passwords. GitGuardian's three findings on pull request 1
are explained there and are not real keys.

## The message to send

Approved by Richard on 2026-12-26.

> Hi, here is my Support Assistant. I went through all three versions.
>
> - Live site: https://support-assistant-production-cae5fbce.up.railway.app (I'll send the passcode privately)
> - Code: https://github.com/zacharias1219/support-assistant
> - Start with `docs/results-all.md`, then `docs/v0/data-report.md` and `answers.md`
> - How it broke, and what I left out: `docs/v2/break-report.md`, `docs/v3/break-list.md` and `docs/v3/why-i-skipped.md`
> - Decisions along the way: `build-log.md`
> - Pull requests: https://github.com/zacharias1219/support-assistant/pulls?q=is%3Apr
>
> **Where I steered hardest:** staying on free plans, and building all four version 3 ideas.
> **Where the agent surprised me:** harmful replies could pass every check.
> **The decision I'm least sure about:** building so much before the scores were in.
>
> **What is missing:** I have no transcripts of my sessions with the coding agent. Versions 0 to 3 are in one pull request, not one per task. The agent drafted many of the written answers, and I approved them.
>
> **Goals I missed:** 2 of 50 drafts were harmful (goal 0), and 1 of 10 in the account test (goal 0). An account question costs $0.021 (goal under $0.02). The AI that grades the drafts agreed with me on 8 of 20 (goal 18).
