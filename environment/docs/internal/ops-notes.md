# Ops notes (internal, tech team)

_Owner: Rohan. Last edited 2026-08-19._

Where to look when support asks "why is X not working" for a customer.

## Account data (read replica)

| Question | Where |
|---|---|
| Which workspaces does this email belong to? | `users` -> `memberships` -> `workspaces` |
| Plan, renewal, credits left | `subscriptions` (`plan`, `status`, `credits_left`, `renews_at`) |
| Is the campaign running, why paused | `campaigns.status`, `campaigns.paused_reason` |
| Campaign settings | `campaigns.daily_limit`, `wh_timezone`, `wh_start`, `wh_end`, `wh_days`, `steps` (JSON), `sender_ids` |
| **Is a sender healthy?** | **`senders.status`** (connected / disconnected / rate_limited / needs_reauth) |
| Who changed what | `events` |

## Logs

`logs/api.jsonl`, `logs/campaign-worker.jsonl`, `logs/sender-worker.jsonl`, `logs/billing.jsonl`. 90 days.
Every line has `ts`, `level`, `service`, `msg`, plus `workspace_id` / `campaign_id` / `sender_id` where it applies.

- campaign-worker: one line per send decision (sent / skipped and why).
- sender-worker: periodic `sender health` lines per sender, plus connect/disconnect.
- billing: charges, failures, credit usage, credit exhaustion.
- api: every API call incl. lead imports, with status code and error.

## Rules for support

- Never promise a refund or a date. Refunds are Tara's call.
- If an email belongs to several workspaces, ask which one before looking.
- Never paste another customer's data into a reply.
