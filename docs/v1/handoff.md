# Handoff: V1

For the session that breaks V1 before V2. Close V1 only when the second score is in `docs/v1/results.md`.

- **Live:** https://support-assistant-production-cae5fbce.up.railway.app, behind a passcode that Richard has. Every push to
  the branch deploys. Logs and memory are in Railway, traces in Richard's Langfuse project.
- **Knowledge:** `kb/cards.jsonl` (116 cards, 108 loaded; stale ones stay out) and `kb/facts.md` (81 confirmed rows, 9
  unconfirmed). `python -m app.ingest` checks for held-out ids and replaces all cards.
- **Exam:** `docs/v0/heldout-ids.txt`. Only the scoring command reads the cases.
- **Scores:** `evals/results/`, one file per version of the app.
- **Decisions:** `build-log.md`.
- **Weak spots:** most kb answers are only partly right (11 of 20); a customer with two problems gets one label; the
  search step was slow on the live app.
- **Not in V1:** the account data, the logs, the gate and the investigation.
