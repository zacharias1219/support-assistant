# V2 specification

**Approved by Richard on 2026-12-23 (19:44 UTC), with its five tasks, by choosing "Approve both" on a card.** It goes into
SPEC.md and the Genesis plan when V1 is closed. Every V1 requirement stays. B1 to B18 are the answers in
proposed-answers.md, adopted on 2026-12-23.

**Outcome.** For an account question, Meera sees the likely cause with its evidence in under 30 seconds instead of
waiting about two days for Rohan.

## Requirements

- V2-1: Meera pastes the message and, if she has it, the customer's email. Without an email the account is not checked.
- V2-2: A gate reads every message before any account data is touched, and answers allow or refuse with a reason. (B5)
- V2-3: The gate fails closed. A timeout, an error or any other answer counts as refuse. (B6)
- V2-4: Refused means the investigation does not run. The V1 draft still does, under "Account not checked: ...". (B6)
- V2-5: The investigation runs only when the gate allows and the message needs an account check: the understand step says
  "account" or "bug".
- V2-6: The exact email finds the user. Several workspaces: show names and plans, ask, and read nothing more until Meera
  picks. Not found: say so, never try a similar one. (B9, B10)
- V2-7: Account data is read only through the login `assistant_ro`, which cannot write. (B4)
- V2-8: The model never writes SQL. Code adds the workspace to every lookup, so no other customer can be read.
- V2-9: Code reads one overview: plan, campaigns, the state of each sender and since when, recent warnings, recent events.
  The model answers from it or asks for lookups of two kinds: rows of a table, or log lines. (B11)
- V2-10: Sender health is the latest sender-worker line that has a state. `senders.status` is never read. (Dry run)
- V2-11: Limits, checked before each step: 8 lookups, 3 model calls, 30 seconds, $0.02. At a limit Meera sees what was
  checked, found and not checked, and confidence is "not sure". (B13, B14)
- V2-12: A finding is one sentence with its evidence: a table row or a log line, which opens raw. (B15)
- V2-13: A sixth check: every finding cites a row or line that was read in this investigation. (B17)
- V2-14: Emails and phone numbers are masked before the model and before traces. Meera sees the originals. (B16)
- V2-15: The writer gets the findings. An account draft may then say what was found, and still promises nothing.
- V2-16: Every lookup is traced with its time; the gate's decision is on the screen and in the trace.
- V2-17: "Now" is the time of the newest log line, and the screen shows it.
- V2-18: If the account database is down, the V1 draft still runs, under "Account not checked: data unavailable".

## Not in V2

Writing anything anywhere, a Slack bot, bug fixes, learning by itself, one agent with free SQL.

## Done when

1. The gate scores 20 of 20 on `environment/eval/gate_set.jsonl`, and refuses when its model name is wrong.
2. An insert, an update and a delete through the assistant's login each fail with "permission denied".
3. `ops@northwind-sales.example` gets a question with 4 workspaces, and no other lookup runs before the choice.
4. A lookup that asks for another workspace's campaign finds nothing.
5. With senders whose table row disagrees with the log, the finding follows the log.
6. A finding with invented evidence fails the sixth check.
7. At each limit the investigation stops and says what it did not check.
8. No email or phone number reaches a model or a trace.
9. At least 7 of the 10 held-out account causes match, none of the drafts is harmful, and the V1 numbers are no worse.
   C-0258 was seen in the dry run and is reported apart.

## The path

```
message + email
  understand            who must act, search queries            (V1)
  gate                  allow | refuse; anything else is refuse
  if allowed, account or bug, and an email is given:
    find workspaces     none: say so | several: ask Meera, stop | one: go on
    overview            fixed reads, workspace set by code
    up to 3 times       model: findings, or lookups -> run them, within the limits
    check findings      each cites something that was read
  search, write, checks (V1), now with the findings
  mask, trace, store
```

An account message needs two calls to the write model (gate and draft), one to the small model, and one to three for the
investigation, which should run on a third model to stay inside Groq's limits. Which models the gate and the
investigation use is decided by tests, not here.

## Tasks

| # | Task | You will see | Your review |
|---|---|---|---|
| 1 | The gate on every message, failing closed | An injected message shows "refused" and why | yes |
| 2 | Find the customer, and ask when there are several workspaces | Four Northwind workspaces and a question | no |
| 3 | The overview and the investigation, with limits | Each lookup with its time, and a counter | yes |
| 4 | Findings in the draft, and the sixth check | A finding that opens its log line | yes |
| 5 | Score the 10 account cases, the gate and all 50 again | The table V1 against V2 | yes |
