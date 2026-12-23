# Product specification — support-assistant, V1

> Status: draft, waiting for Richard. No product code until Richard approves it through Genesis.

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

## Non-functional requirements

- NFR-1: A draft appears in under 10 seconds. "10 seconds, $0.02" (A19). Budget: understand 1, search 1, write 3, one retry 3, the rest 1, spare 1.
- NFR-2: A draft costs under $0.02 (A19). Dry run: (2,900 x $0.33 + 730 x $0.71) / 1,000,000 = about $0.0015, or about $0.003 with a retry.
- NFR-3: Emails and phone numbers are masked "Before storing cards and before traces". (A9)
- NFR-4: Every draft has a trace: "Every stage with time, tokens, cost and cards found. Never an email or phone number." (A20)
- NFR-5: No wrong price and no promise reaches Meera unmarked. "It must never state a wrong price or make a promise." (My thought)
- NFR-6: No held-out conversation is ever in the knowledge base. (AGENTS.md)
- NFR-7: Secrets live in .env or the host's settings, never in the repository, logs or traces. (AGENTS.md)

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
| Tracing | nothing changes; the failure is logged |
| Host | the site does not open; Meera works as she does today |

## Non-goals

- Sending anything to a customer.
- Looking inside an account or the logs. That is V2.
- Slack integration, user accounts, automatic sync, response caching, or an LLM judge inside the app.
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
