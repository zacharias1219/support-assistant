# V2 research and tests

2026-12-24. V1's store, search, models, screen, tracing and host stay as they are.

## Where the account data lives

A second Neon project, apart from the knowledge base. Neon's free plan allows 100 projects with 1 GB each
([plans](https://neon.com/docs/introduction/plans)). Expected rows: users 200, workspaces 120, memberships 204,
subscriptions 120, campaigns 250, senders 259, events 1,176. That is 8 MB, and 38 MB more with the logs.

The login that `load_accounts.py` makes, tried locally: reading a row works; an insert, an update and a new table each fail
with "permission denied", even in a transaction opened for writing. It must be shown again on Neon.

## Logs: a table or files?

90,280 lines, 17 MB of files. Both ways found the same lines.

| Question | Table | Files | Text for the model |
|---|---|---|---|
| Latest line of one sender | 2 ms | 100 ms | 254 characters |
| Errors of one campaign, 3 days | 2 ms | 182 ms | 246 characters |
| One workspace, one day | 2 ms | 174 ms | 3,941 characters |

At 100 times the size, files take 10 to 18 seconds a question. The table would need 3.8 GB, over the free 1 GB, so old
lines would have to go. Times are from a local database; Neon adds the network.

## The gate

Not tested yet: Groq's daily limit was used up. 20 messages through two models are 40 calls.

## Three designs for the investigation

| | A. General agent | B. Overview, then agent | C. Fixed steps per problem |
|---|---|---|---|
| How | The model starts with nothing and calls read tools until it has a cause | Code reads one overview: plan, campaigns, sender states, recent warnings and events. The model answers from it, or asks for more | "Not sending" runs these queries, "billing" runs those |
| Tools | rows, log lines | The same two, limited to the workspace | None |
| Model calls | 5 to 10 | 1 to 3 | 1 |
| Cost | about $0.02 | about $0.003 | about $0.001 |
| Breaks first | Groq's limit of 8,000 tokens a minute | A cause that is not in the overview takes extra lookups | Any problem nobody planned for |
| A week teaches | Which tools it uses | Which causes the overview misses | Little |

The workbook expects A, and says to choose it over a bigger design. **I recommend B:** it is A with a head start, and it
fits Groq's limits. The overview is small: 766 tokens in the middle case, 1,097 at most.

## Limits, with arithmetic (design B)

- Call 1: instructions 800 + message 200 + overview 800 = 1,800 tokens. Each round of lookups adds about 800.
- Three calls: 1,800 + 2,600 + 3,400 = 7,800 tokens in, about 750 out. This just fits 8,000 tokens a minute.
- Cost at $0.33 and $0.71 per million: $0.0026 + $0.0005 = about $0.003. The limit of $0.02 leaves room.
- Time: 3 calls at 1 to 2 seconds plus 8 lookups at about 0.2 = 5 to 8 seconds. The limit is 30.

The token counts are estimates, except the overview, which was measured as characters divided by 4.

## What Groq's limits mean

This account gets 100 requests a day and 8,000 tokens a minute per model. An account question adds a gate call and up
to three investigation calls, so about 25 to 50 such messages fit in a day if the work is spread over models. One round
of tests on the 10 held-out account cases uses about 40 requests. [Groq's page](https://console.groq.com/docs/rate-limits)
calls these the base limits of the Developer plan, so it is not clear that paying raises them. The account's own limits
page shows what applies.
