# V1 research: options for the open choices

Checked 2026-12-23. No recommendation here; Richard decides. Scale: 116 draft cards, about 12,000 tokens in
all, plus about 3,000 tokens of facts.

## Model provider

| Option | Price per 1M tokens, in / out | Works from this workspace? | What breaks first |
|---|---|---|---|
| Groq, already connected: gpt-oss-120b writes, gpt-oss-20b understands | $0.33 / $0.71 and $0.17 / $0.36 | Yes, tested with two tiny calls | Limits seen on this account: 100 requests a day and 8,000 tokens a minute per model. The whole-KB test needs about 16,000 tokens per question, so it cannot run. The Step 26 test would take about three days. |
| OpenAI key | not checked yet | Yes, as a network secret | One more account and key |
| Claude: Sonnet 5.6 writes, Haiku 5.5 understands | $2 / $10; Haiku 5.5 $0.10 / $0.50 | A key from another organisation can be refused in cloud sessions | The tests would have to run on Richard's PC or the host |

Arithmetic at $2 / $10: a draft is about 4,500 tokens in and 600 out, so $0.009 + $0.006 = $0.015.
The Step 26 test (150 answers plus 150 judgements) is about 1.5M in and 135k out, so about $4.30.

Sources: [Groq limits](https://console.groq.com/docs/rate-limits), [Groq prices](https://console.groq.com/docs/models).

## Knowledge store

| Option | What it is | Cost | What breaks first |
|---|---|---|---|
| Tiger Data | Managed Postgres; the workbook's default | Two free services on every plan | The pricing page does not state the free services' storage or extensions; check after sign-up |
| Railway Postgres | Postgres beside the app, one account fewer | Shares Railway's $5 of usage | pgvector must be confirmed; keyword search is plain Postgres, not BM25 |

Source: [Tiger plans](https://www.tigerdata.com/docs/deploy/tiger-cloud/tiger-cloud-aws/pricing-and-account-management).

## Embeddings

| Option | Size | Cost | What breaks first |
|---|---|---|---|
| fastembed bge-small-en-v1.5 | 384 | $0, runs in the app | Memory on a small host |
| OpenAI text-embedding-3-small | 1536 | under $0.01 for all cards (price from the workbook) | One more network call per search |

## Host

| Option | Cost | What breaks first |
|---|---|---|
| Railway Free | $0, $5 of usage a month | 0.5 GB RAM per service; sleeps when idle |
| Railway Hobby | $5 a month, includes $5 of usage | Nothing at this size |
| Vercel | free tier | Reloads the embedding model on a cold start |

Source: [Railway plans](https://docs.railway.com/pricing/plans).

## Tracing

| Option | Cost | What breaks first |
|---|---|---|
| Langfuse Cloud | Free: 50,000 units a month, 30 days, 2 users, no card | History older than 30 days |

Source: [Langfuse pricing](https://langfuse.com/pricing).

## Search method and screen
Search is decided by the Step 26 test, not by reading. Screen: shadcn/ui in a Vite React app served by FastAPI
(workbook default), or a plain page with no build step like mock/index.html.
