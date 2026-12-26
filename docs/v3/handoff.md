# Handoff: V3

Richard accepted the build on 2026-12-26, with the goals it missed. Numbers: `results.md` in this folder.

- **Live:** https://support-assistant-production-cae5fbce.up.railway.app, with the account data and the Slack bot in a test workspace.
- **What is new since V2:** each sentence is checked against its sources, a message is split into its questions, a handover says who,
  why and what is missing, edited replies become proposals, contradictions with the facts are found, a bug gets a report for
  engineering, and the Results page shows how far the assistant is from answering alone.
- **It never sends.** A person reads every draft. The Slack bot answers nobody until 300 drafts are judged with 0 harmful and under
  10% edited.
- **Missed goals:** 2 harmful drafts of 50 and 1 of 10 account cases (goal 0), an account case costs $0.0210 (goal under $0.02), and
  the judge gives Richard's grade on 8 of 20 drafts (goal 18).
- **Weak spots:** promised results that no check knows yet, and the old $99 price for customers who do not say when they subscribed.
- **Not seen working yet:** the ten-case score on pull requests. It skips pull request 1, so the next one shows it.
- **Live speed** of V3 is not measured, because the scoring runs waited for free limits.
- **Free limits:** 100 requests a day for each Groq model, shared by the live app and any scoring on Groq.
- **To tune further:** `python -m evals.practice`, never the 50. They were scored twice for V3 and count for less each time.
