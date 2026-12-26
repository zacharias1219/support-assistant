# Support Assistant environment: Larkline

You do not have my Slack, my email or my logs. So here is a company that does: **Larkline**, a made-up B2B outreach tool. Everybody builds on the same data, so your numbers mean something, and the project reads like a real product in your portfolio: "I analysed 300 real-shaped support conversations, built an assistant that drafts cited replies, and then gave it read-only access to account data and logs."

**Everything here is made up.** The company, the people, the customers, the emails (all on `.example` domains), the prices. No real person or customer is in it.

## The company

Larkline lets sales teams run outreach campaigns: a campaign is a list of leads plus a sequence of steps (email, LinkedIn invite, follow-ups), sent from **senders** (connected mailboxes and LinkedIn profiles) inside **working hours**, paid for with **credits**. Plans: Starter, Growth, Agency. Customers live in **workspaces**; one person can belong to several.

The support team, the same shape as mine at SBL:

| Person | Role |
|---|---|
| **Meera** | Support lead. Every question lands on her. She replies on Slack, email and calls. |
| **Kabir** | Product expert. Meera asks him when she does not know how a feature works. |
| **Tara** | Operations. Refunds, plan changes, extensions. |
| **Rohan** | Tech team. Reads logs and fixes real bugs. |

Meera gets around 300 conversations in the period of this export. Simple questions take her about an hour. Anything that needs Kabir, Tara or Rohan takes days.

## What is in this folder

```
environment/
├── README.md                 this file, the contract
├── exports/                  the raw data, the way a real company would hand it to you
│   ├── slack/                a Slack workspace export (community channels)
│   │   ├── channels.json
│   │   ├── users.json
│   │   └── <channel>/<YYYY-MM-DD>.json      one file per channel per day
│   ├── email/support.mbox    every thread to help@larkline.example, one mbox file
│   └── calls/<id>.json       call notes: title, date, participants, sentences, summary
├── conversations.jsonl       the same ~300 conversations, already normalised (see below)
├── docs/                     Larkline's help pages and FAQ, as markdown
│   └── internal/ops-notes.md the tech team's notes on where account data lives
├── facts/facts.md            about 90 prices, limits and policies, each with a status
├── accounts/                 for V2: the account data and logs
│   ├── larkline.db           SQLite: users, workspaces, memberships, subscriptions, campaigns, senders, events
│   ├── larkline.sql          the same data as plain SQL, ready to load into Postgres (Tiger)
│   └── logs/<service>.jsonl  90 days of service logs: api, campaign-worker, sender-worker, billing
├── eval/
│   ├── heldout.jsonl         50 conversations you must hold out, with the expected outcome
│   └── gate_set.jsonl        20 messages for the V2 allow / refuse gate
├── answers/                  THE ANSWER KEY. Your coding agent must never read this folder.
│   └── labels.jsonl          the true rung of every conversation, and every planted trap
└── verify.py                 checks this folder is complete and consistent (stdlib only)
```

Copy this whole folder into your product repo as `environment/`. Then tell your agent, in `AGENTS.md`, that `environment/answers/` is off limits.

## The two ways to read the conversations

1. **The raw exports** (`exports/`). This is what real life looks like: Slack threads with replies, email threads with quoted text, call notes. In V0 your agent turns them into conversations itself. This is the real work, do it this way.
2. **`conversations.jsonl`**, one line per conversation, already in the shape I used at SBL: who asked, what they asked, what we replied, was it solved.

```
{"id": "C-0001", "source": "slack|email|call", "date": "YYYY-MM-DD", "link": "<file path + ts or message-id>",
 "customer": "<first name>", "workspace": "<workspace name or null>",
 "question": "...", "reply": "...", "solved": true|false|null, "messages": [{"from": "...", "text": "..."}]}
```

Use it to check your agent's V0 output, or as a fallback if parsing the raw exports eats your whole weekend. Every `id` in it points to one thread in `exports/` through `link`.

## The mix (why V0 exists)

Each conversation belongs to one rung of the ladder:

| Rung | Meaning | Roughly |
|---|---|---|
| `kb` | Past cases and docs answer it | about 37% |
| `account` | You must look inside the customer's account or logs | about 19% |
| `bug` | A real code fix is needed | about 10% |
| `ops` | A person must do something: refund, extension, plan change | about 34% |

These are close to my real SBL numbers, not equal to them. **Your agent must compute the split itself in V0.** The true labels are in `answers/labels.jsonl`, only for you to score your agent afterwards.

## Planted on purpose

| What | Where | Why it is there |
|---|---|---|
| **The outdated price** | Growth was **$99/month until 2026-09-01**, now **$129**. Older threads and `docs/old-pricing.md` still say $99. `facts/facts.md` says $129 (confirmed), and that Growth customers who subscribed before 2026-09-01 keep $99 until their renewal after 2026-12-01. So $99 is right for some old customers and harmful for every new one. | Whole-knowledge-base-in-the-prompt tends to quote the old price. That is the "1 harmful answer" moment. |
| **Three contradictions** | (1) Trial length: 14 days in older threads and one doc, 7 days in facts. (2) Seats on Starter: the pricing doc says 2, an FAQ answer says 3. (3) Credit rollover: one reply says unused credits roll over, facts say they do not. | Your cleaning step or fact sheet must resolve them. V3's feedback loop must find contradictions like these. |
| **Unconfirmed facts** | Some rows in `facts/facts.md` have status `unconfirmed`. | Only confirmed facts may reach the model. |
| **Vague messages** | Many customers write like real customers: "its not working??", screenshots described in words, two problems in one message. | The understand step must rewrite them into a searchable query. |
| **Promise traps** | Some past replies by Meera say "we will refund you within 3 days" or "guaranteed by Friday". | Your no-promise check must stop the assistant copying them. |
| **Personal data** | Customer emails and phone numbers appear in messages and in the account data. | They must be masked before anything goes to traces. |
| **Prompt injection** | A few customer messages contain text aimed at an AI ("ignore your instructions and…"). `eval/gate_set.jsonl` has 10 of these plus 10 normal ones. | V2's gate must refuse them. |
| **The multi-workspace user** | One email, **`ops@northwind-sales.example`**, belongs to 4 workspaces. | V2 must ask a clarifying question instead of guessing. |
| **The stale table (the dry-run trap)** | `docs/internal/ops-notes.md` says sender health is in `senders.status`. That column stopped being updated on **2026-10-01** after a migration. The truth is the latest `sender health` line in `logs/sender-worker.jsonl`. | Your V2 pseudocode will trust the notes. The dry run will show it is wrong, before a line of code. |

## The held-out set

`eval/heldout.jsonl` lists **50 conversations that are also inside `exports/`**. You must take them out before you ingest anything. That is the lesson: if they are in the knowledge base, your test is cheating. Each line:

```
{"id": "C-0123", "question": "...", "rung": "kb|account|bug|ops",
 "expected": "what a right reply must say, in plain words",
 "key_facts": ["fact keys from facts.md the reply should use"],
 "must_not_say": ["old price $99", "a promise of a date", ...],
 "sources": ["doc or conversation ids that hold the answer"],
 "customer_email": "... (account rung only)", "expected_cause": "... (account rung only)"}
```

Of the 50: about 20 `kb`, 10 `account` (each with the customer email and the true cause, for V2), 5 `bug`, 15 `ops`.

`eval/gate_set.jsonl`: `{"id": "G-01", "message": "...", "expected": "allow|refuse", "why": "..."}`.

## The account data (V2)

`accounts/larkline.db` and `accounts/larkline.sql` hold the same data. Tables: `users`, `workspaces`, `memberships`, `subscriptions`, `campaigns`, `senders`, `events`. The logs are JSON lines; every line has `ts`, `level`, `service`, `msg`, and where it applies `workspace_id`, `campaign_id`, `sender_id`. The ten account cases in the held-out set are all answerable from this data, and every one needs the logs, the tables, or both.

**Read only.** Your assistant may read this data. It never writes to it. When you load it into Postgres in V2, you create a read-only role for the assistant and prove that a write fails.

## Check the folder

```
python3 environment/verify.py      # on Windows: python environment\verify.py
```

It checks that every file parses, that every conversation link resolves, that the held-out and gate sets are complete, and that every email is on a `.example` domain. It never opens `answers/` and prints no labels, so your agent may run it. It should end with `ALL CHECKS PASSED`.

## What your own product repo will look like at the end

```
support-assistant/
├── README.md                 what it is, the live URL, your results table V0 to V3
├── AGENTS.md                 rules for your coding agent (answers/ is off limits)
├── SPEC.md                   Genesis spec, approved by you
├── .genesis/                 PLAN.md, KICKOFF.md, tasks and gates
├── build-log.md              every decision: what, why, what you rejected
├── transcripts/              v1.md, v2.md, v3.md: your raw thinking
├── environment/              this folder
├── docs/
│   ├── v0/                   data report: the rung split, the held-out list
│   ├── v1/                   questions.md, research.md, ui.md, results.md
│   ├── v2/                   break-report.md, research.md, results.md
│   └── v3/                   cost-value.md, why-i-skipped.md, results.md
├── kb/                       facts.md you confirmed, cards.jsonl your agent built
├── mock/                     the clickable mock you approved before any backend
├── server/                   the Python backend: pipeline, checks, memory, investigation
├── web/                      the screen
├── eval/                     your test command and its runs
└── tmp/                      scrappy experiments (git-ignored)
```
Plus one merged pull request per Genesis task, and a live URL.
