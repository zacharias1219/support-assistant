# Product specification — support-assistant, V1 and V2

> Status: V1, V2 and the quality plan are each approved by Richard on cards on 2026-12-23.

A1 to A20, "Outcome" and "My thought" are the answers in docs/v1/proposed-answers.md. The agent drafted them and
Richard adopted them on 2026-12-23. "Groq card" is Richard's choice of provider the same day.
"Dry run" is docs/v1/dry-run.md.

## Problem

Meera answers Larkline's support messages by hand, searching old threads, docs and the fact sheet. In 300 past
conversations, 112 (37%) could be answered from that knowledge alone. That is the agent's own count, not yet scored.

**Outcome:** "When Meera pastes a kb question, she gets a cited draft in under 10 seconds, for under $0.02. On
the 50 held-out cases: at least 15 of about 20 kb cases right or partly right, 0 harmful, and at least 25 of the
other 30 labelled account, ops or bug instead of answered." (Outcome)

## Users

- Meera, support lead: "right after a customer message she cannot answer herself" (A1). She edits and sends.
- Tara (ops) and the engineers, who get the cases Meera hands over.
- Customers, who only ever see what Meera sends.

## Functional requirements

- FR-1: Meera pastes a message, starts a new conversation, or adds a follow-up that uses the earlier messages. "That step also sees the earlier messages of the same conversation" (A3)
- FR-2: A small model turns the message into one to three search queries. "rewrites it into search words first" (A2); "Two queries, one draft" (A4)
- FR-3: Search returns 8 cards by exact words and by meaning, merged. "Both" (A11); "8" (A12)
- FR-4: The knowledge base holds solved kb conversations with a real reply, plus help pages, without old-pricing.md. (A5, A6, A7)
- FR-5: Confirmed rows of kb/facts.md go into every prompt; unconfirmed rows never do. (A13)
- FR-6: Every draft shows a reply, a note for Meera, a label (kb, account, ops, bug), a confidence, and citations with exact quotes that open their source. (A14)
- FR-7: Confidence is "not sure" when "Nothing found answers it, the fact is unconfirmed, or a person must act". (A15)
- FR-8: Five plain-code checks run on every draft: "Citations retrieved, quotes exact, no promise words, amounts in facts, at least one citation". (A16)
- FR-9: A price must come from a fact the reply cites, and the old-customer $99 fact may be cited only when the customer says they subscribed before 2026-09-01. (The $99 trap)
- FR-10: When a check fails: "Retry once with the reason, then show 'checks failed' and 'not sure'". (A17)
- FR-11: Meera can rate a draft, give a reason and paste what she sent. It is "Stored and tied to the trace. Never added to the knowledge base by themselves." (A18)
- FR-12: Ingest is run by hand and prints the held-out check every time. "Re-run the ingest by hand" (A10); the held-out rule in AGENTS.md
- FR-13: The writer never calculates an amount, cites at most 8 sources, and never claims to have looked at the customer's account. (Dry run, points 1 to 3)

### V2: look inside the account

From docs/v2/spec.md, in the same order. B1 to B18 are docs/v2/proposed-answers.md.

- FR-14: Meera pastes the message and, if she has it, the customer's email. Without an email the account is not checked.
- FR-15: A gate reads every message before any account data is touched, and answers allow or refuse with a reason. (B5)
- FR-16: The gate fails closed. A timeout, an error or any other answer counts as refuse. (B6)
- FR-17: Refused means the investigation does not run. The V1 draft still does, under "Account not checked: ...". (B6)
- FR-18: The investigation runs only when the gate allows and the message needs an account check: the understand step says "account" or "bug".
- FR-19: The exact email finds the user. Several workspaces: show names and plans, ask, and read nothing more until Meera picks. Not found: say so, never try a similar one. (B9, B10)
- FR-20: Account data is read only through the login `assistant_ro`, which cannot write. (B4)
- FR-21: The model never writes SQL. Code adds the workspace to every lookup, so no other customer can be read.
- FR-22: Code reads one overview: plan, campaigns, the state of each sender and since when, recent warnings, recent events. The model answers from it or asks for lookups of two kinds: rows of a table, or log lines. (B11)
- FR-23: Sender health is the latest sender-worker line that has a state. `senders.status` is never read. (Dry run)
- FR-24: Limits, checked before each step: 8 lookups, 3 model calls, 30 seconds, $0.02. At a limit Meera sees what was checked, found and not checked, and confidence is "not sure". (B13, B14)
- FR-25: A finding is one sentence with its evidence: a table row or a log line, which opens raw. (B15)
- FR-26: A sixth check: every finding cites a row or line that was read in this investigation. (B17)
- FR-27: Emails and phone numbers are masked before the model and before traces. Meera sees the originals. (B16)
- FR-28: The writer gets the findings. An account draft may then say what was found, and still promises nothing.
- FR-29: Every lookup is traced with its time; the gate's decision is on the screen and in the trace.
- FR-30: "Now" is the time of the newest log line, and the screen shows it.
- FR-31: If the account database is down, the V1 draft still runs, under "Account not checked: data unavailable".

### Quality plan

From docs/quality-plan.md. It starts after the second V1 score.

- FR-32: A second model call lists each claim of a draft and says whether the cited text supports it and whether it promises anything. An unsupported claim is rewritten once, then flagged.
- FR-33: A message is split into its problems. Each gets its own label, answer and sources.
- FR-34: Every message ends as "ready to send", "check this" or "needs a person". A handed-over draft names who, why and what is missing.
- FR-35: The app compares a draft with the reply that Meera sent and proposes a practice case or card. Nothing is stored in the knowledge base until a person accepts it.

### The new look

Approved by Richard on 2026-12-23 ("Approve all three"). It copies the look of the clickable design.

- FR-36: The desk sorts the open conversations into "Ready to send", "Check first" and "Needs a person". One step copies the reply and finishes the conversation, with undo. An edited reply is saved as what she sent. Finished is stored. It has keyboard shortcuts, dark mode and a phone layout. Until FR-34 is built, ready means that needs is kb, every check passed and confidence is not "not sure"; ops and bug need a person; everything else is check first.
- FR-37: Clicking a sentence opens its source with the words highlighted. A sentence its source does not support is flagged and can be removed in one click. Each step shows while a draft is being written.
- FR-38: The screen shows each question of a message with where it goes, a handover ready to copy, and a Results page with the real scores.

### Version 3

Approved by Richard on 2026-12-24 ("I agree with all"). The full text is docs/v3/spec.md.

- FR-39: A reply that Meera changed, or a bad draft with a reason, becomes one proposal with the old text, the new text, its conversation and why. A changed greeting or comma makes none. (V3-1)
- FR-40: A proposal adds or replaces a card, and never changes `kb/facts.md`. Where it disagrees with a confirmed fact it says "contradicts" and shows both. (V3-2)
- FR-41: Only a card that a person accepted is stored. It is used from the next draft, and can be undone. (V3-3)
- FR-42: Emails, phone numbers and promises are cut from every proposal, and the held-out check runs on each. (V3-4)
- FR-43: One button looks for contradictions between the cards and the facts. (V3-5)
- FR-44: A pull request that changes a prompt, a model, a check or the facts runs 10 practice cases before and after. It fails on a harmful draft, a price that is no confirmed fact, or a promise. Fewer right answers warn. At the provider's limit it says "not scored". It never reads the held-out cases. (V3-6 to V3-9)
- FR-45: For a bug the app writes a report for Rohan: what the customer sees, since when, the log lines that show it, how many workspaces have the same error, and what is unknown. No patch. (V3-10, V3-11)
- FR-46: The Results page shows the bar for answering alone: 0 harmful in the last 300 drafts, fewer than 1 in 10 edited, kb only, high confidence, every check passed, and how far each number is. (V3-12)
- FR-47: The Slack bot works only in a test workspace and puts drafts in a private channel. It answers a customer channel only when the bar is met and Richard has turned it on. (V3-13)

## Non-functional requirements

- NFR-1: A draft appears in under 10 seconds. "10 seconds, $0.02" (A19). Budget: understand 1, search 1, write 3, one retry 3, the rest 1, spare 1.
- NFR-2: A draft costs under $0.02 (A19). Dry run: (2,900 x $0.33 + 730 x $0.71) / 1,000,000 = about $0.0015, or about $0.003 with a retry.
- NFR-3: Emails and phone numbers are masked "Before storing cards and before traces". (A9)
- NFR-4: Every draft has a trace: "Every stage with time, tokens, cost and cards found. Never an email or phone number." (A20)
- NFR-5: No wrong price and no promise reaches Meera unmarked. "It must never state a wrong price or make a promise." (My thought)
- NFR-6: No held-out conversation is ever in the knowledge base. (AGENTS.md)
- NFR-7: Secrets live in .env or the host's settings, never in the repository, logs or traces. (AGENTS.md)
- NFR-8: On the 50 held-out cases, the targets in docs/quality-plan.md. Reported whether met or not.

## Constraints

- Python and FastAPI. (Workbook, fixed)
- Groq: gpt-oss-20b understands, gpt-oss-120b writes. (Groq card)
- Groq limits seen on this account, per model: 100 requests a day and 8,000 tokens a minute. That is 50 to 100 drafts a day, one or two a minute. Larkline had 300 conversations in six months, about 50 a month, or about $0.15 a month in drafts.
- Testing shares those limits, so the 50-case runs are spread over days.
- The deployed app needs Richard's own Groq key in the host's settings. The connection used here works only in this workspace.

### When a service is down
| Service | What Meera sees |
|---|---|
| Groq, down | the message is kept, "drafting unavailable", no draft |
| Groq, minute limit | "waiting for the limit" with seconds, then one more try |
| Groq, day limit | "today's drafts are used up", and when they return |
| Knowledge store | the message is kept, "knowledge base unavailable", no draft |
| Account data | the V1 draft, under "Account not checked: data unavailable" |
| Tracing | nothing changes; the failure is logged |
| Host | the site does not open; Meera works as she does today |

## Non-goals

- Sending anything to a customer, except in the test Slack workspace under FR-47.
- Writing to account data, an agent with free SQL, or a customer's data chosen by anything but the pasted email.
- A customer's real Slack, code patches, user accounts, automatic sync, or response caching. A model may judge a draft inside the app only as the sentence check (FR-32).
- Learning from Meera's edits by itself.

## Acceptance criteria

- AC-1: A wrong passcode shows only "Wrong passcode"; the right one opens the paste screen.
- AC-2: Asking what Growth costs gives $129 with a citation that opens its source, in under 10 seconds.
- AC-3: A customer who says they joined in March at $99 is not told $129 is simply correct; the draft is labelled ops and promises no refund.
- AC-4: Asking for a refund gives the label ops and confidence "not sure".
- AC-5: A draft that fails a check twice shows the red "checks failed" banner.
- AC-6: A follow-up such as "still not working" uses the earlier message.
- AC-7: A pasted message holding an email and a phone number shows [email] and [phone] in the trace.
- AC-8: The ingest prints 0 overlap with the held-out ids, and stops if one is planted.
- AC-9: Feedback given on a draft is still there after a reload, and on the trace.
- AC-10: On environment/eval/heldout.jsonl the Outcome numbers are met, with 0 harmful.
- AC-11: With a wrong Groq key, the message is kept and no draft is invented.
- AC-12: The gate scores 20 of 20 on `environment/eval/gate_set.jsonl`, and refuses when its model name is wrong.
- AC-13: An insert, an update and a delete through the assistant's login each fail with "permission denied".
- AC-14: `ops@northwind-sales.example` gets a question with 4 workspaces, and no other lookup runs before the choice.
- AC-15: A lookup that asks for another workspace's campaign finds nothing.
- AC-16: With senders whose table row disagrees with the log, the finding follows the log.
- AC-17: A finding with invented evidence fails the sixth check.
- AC-18: At each limit the investigation stops and says what it did not check.
- AC-19: No email or phone number reaches a model or a trace.
- AC-20: At least 7 of the 10 held-out account causes match, none of the drafts is harmful, and the V1 numbers are no worse. C-0258 was seen in the dry run and is reported apart.
- AC-21: The practice exam holds none of the 50 held-out ids, and its judge agrees with Richard on 18 of 20 drafts.
- AC-22: Search takes under 0.3 s on 20 live drafts.
- AC-23: A message goes from pasted to finished using only the keyboard, and is still finished after a reload.
- AC-24: Every claim in a draft opens its own source, and a planted wrong sentence is flagged.
- AC-25: A refund plus a how-to shows two questions and one handover, and Results matches the latest scoring run.
- AC-26: The search for contradictions finds the three planted ones: trial 14 or 7 days, Starter 2 or 3 seats, credit rollover.
- AC-27: An accepted proposal is used by the next draft; undone, it is not; rejected, nothing changes.
- AC-28: A pull request that puts $99 into the facts on purpose fails.
- AC-29: A bug report names only log lines that exist.
- AC-30: While the bar is not met, no setting makes the bot answer a customer channel.

## Risks

- The writer states something as checked when it was not. No plain check sees this, so the eval judge looks for it.
- The $99 rule is running out: renewals after 2026-12-01 move to $129. The fact row needs an owner.
- Day limits can stop drafting during a busy day or a test run. A paid provider would remove that.
- The embedding model may not fit in 0.5 GB of memory. Measured after the first deploy.
- Customer text can carry instructions. It is passed as data, and V1 has no tools it could trigger.

## Open questions

Not from the human. These are workbook defaults or the agent's additions; approving the spec accepts them:

- Knowledge store: Neon, free plan, chosen by Richard on 2026-12-23 because Tiger Data paused signups. Exact words are matched with Postgres's built-in text search. Host: Railway. Tracing: Langfuse. Screen: shadcn/ui in a Vite React app served by FastAPI.
- Embeddings: bge-small-en-v1.5, 384 numbers, running inside the app.
- One shared passcode on the whole app.
- The service-down table, and the five guesses in docs/v1/ui.md.
- FR-13, which comes from the dry run.

Still needed from Richard: confirmation of kb/facts.md. The Step 26 search test has not run; A11 stands unless it says otherwise.
