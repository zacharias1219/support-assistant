# support-assistant

Meera pastes a customer message and gets a cited, checked draft she can edit and send. The spec is in SPEC.md
and the plan in .genesis/PLAN.md. Built so far: pasting a message
gives a draft with its label, confidence and sources, and shows the pieces found, the time and the cost. Five
plain-code checks run on every draft (`app/checks.py`). A draft that fails is written once more, and if it fails again
the page says "Checks failed". Conversations are kept, a follow-up uses the earlier messages, and Meera can rate each
draft. The desk sorts open conversations into ready to send, check first and needs a person, and copying a reply
finishes one. Every message passes a gate (`app/gate.py`). With the customer's email, and `ACCOUNTS_READONLY_URL` in
`.env`, an account question is looked into with read-only lookups (`app/investigate.py`). What is stored has no emails or phone numbers, and never enters the knowledge base.

Every sentence of a draft is then checked against its sources (`app/claims.py`). Edited replies become proposals that a
person accepts or rejects (`app/proposals.py`), one button looks for contradictions with the facts, a bug gets a report
for engineering, and the Results page shows how far the assistant is from answering alone (`app/bar.py`).

## Results

Live, behind a passcode: https://support-assistant-production-cae5fbce.up.railway.app

| | V0 data | V1 | V2 | V3 |
|---|---|---|---|---|
| Split: kb / account / bug / ops | 37% / 20% / 10% / 33% | | | |
| Agreement with the answer key | 299 of 300 (99.7%), labelled with the staff reply in view | | | |
| 50 held-out: right / partly | | 6 / 15, then 5 / 6 | 6 / 7 | 6 / 9, then 6 / 10 |
| 50 held-out: not sure / wrong | | 22 / 4, then 31 / 5 | 32 / 3 | 34 / 0, then 32 / 0 |
| 50 held-out: harmful | | 3, then 3 | 2 | 1, then 2 |
| Account cases: cause matched (of 10) | | 0, it cannot look | 6 | 7, then 7 (6 of 9 without C-0258) |
| Gate (of 20) | | no gate | 20 | 20, the gate did not change |
| Median seconds per message | | 1.3 | 4.0 on account cases | not known: the run waited for free limits |
| Median cost per message | | $0.0015 | $0.0016, and $0.0095 on account cases | $0.0073, and $0.0210 on account cases (first score $0.0072 and $0.0221) |
| The V3 number | | | | 3 of 3 planted contradictions found |

V3 was scored twice. The second time it met the goal for help questions (16 of 20, goal 15) and handed over all 30 others,
but 2 drafts were harmful (goal 0). More in
[docs/v3/results.md](docs/v3/results.md). Where it started, and what each row means: [docs/results-all.md](docs/results-all.md).

## Run it

Needs Python 3.13, Node 22 and pnpm.

```
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt      # Windows: .venv\Scripts\pip
cd web && pnpm install && pnpm build && cd ..
```

Put a long passcode of your own in `.env` as `APP_PASSCODE=...`; the file is never committed. Then:

```
.venv/bin/uvicorn app.main:app --env-file .env     # Windows: .venv\Scripts\uvicorn
```

Drafting also needs `DATABASE_URL` (see below) and `GROQ_API_KEY` in `.env`. The confirmed rows of `kb/facts.md` are
read when the app starts, so restart it after changing them.

Open http://localhost:8000. The first start downloads the embedding model, about 67 MB.
To run the tests, build `web` first, set `DATABASE_URL`, then `.venv/bin/python -m pytest`. The tests work in a
schema of their own and do not touch your cards.

## Load the knowledge base

Create a free project on [Neon](https://neon.com), click Connect, and copy the connection string into `.env` as
`DATABASE_URL=...`. Any Postgres with pgvector works. Then:

```
.venv/bin/python -m app.ingest                     # Windows: .venv\Scripts\python
```

It prints the held-out check, and stops without storing anything if there is an overlap. Run it again after
changing `kb/cards.jsonl`; it replaces the old cards.

## See the traces

Create a free project on [Langfuse](https://langfuse.com), make API keys in its settings, and add to `.env`:

```
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://cloud.langfuse.com       # the address Langfuse shows next to the keys
```

Every draft then leaves one trace with the time, tokens, cost and cards of each stage. Emails and phone numbers are
masked before they leave the app; names are not. Without the keys the app works and leaves no traces.

## Score it

```
.venv/bin/python -m evals.run                      # Windows: .venv\Scripts\python
```

It drafts a reply to each of the 50 held-out messages, runs the plain checks, and asks a second maker's model to judge
the reply against the expected one. It needs `DATABASE_URL` and `GROQ_API_KEY`. Groq's free plan allows 100 requests a
day, so it can take two days: when it stops, run it again and it goes on. `--cases evals/practice.jsonl` tries it on
four practice messages; their answers are in the knowledge base, so that score means nothing.

`python -m evals.gate` checks the gate on 10 messages it must refuse and 10 it must allow. Add a model name to try
another model.

`python -m evals.practice --part 1` scores 40 of 160 past conversations that are not held out. Tune on those.
A pull request that changes a prompt, a model, a check or the facts runs ten of them before and after
(`.github/workflows/score.yml`). It needs `GROQ_API_KEY` in the repository's secrets.

## Slack, in a test workspace only

Make a Slack app with the bot scopes `chat:write`, `channels:history` and `groups:read`, subscribe it to `message.channels`
at `https://YOUR-SITE/slack/events`, and set these for the server: `SLACK_SIGNING_SECRET`, `SLACK_BOT_TOKEN`,
`SLACK_TEST_TEAM` (the workspace's id) and `SLACK_REVIEW_CHANNEL` (the id of a private channel with the bot in it). Drafts
then go to that channel. `SLACK_ANSWERS=on` lets it answer a customer, and only once the Results page says the bar is met.

## Put it online

Railway builds the Dockerfile in this folder. Set `APP_PASSCODE` in the service's Variables, never in the code.
Then check the live site: `LIVE_URL=https://... .venv/bin/python scripts/check_live.py`
