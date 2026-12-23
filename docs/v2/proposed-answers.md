# V2: proposed answers to the eighteen questions

Drafted by the agent on 2026-12-24 from the breaks, the account data and a dry run. **Adopted by Richard on 2026-12-23
(19:42 UTC) by choosing "Adopt all of it" on a card.** They are not words Richard typed.

**Outcome.** For an account question, Meera sees the likely cause with its evidence in under 30 seconds, instead of
waiting about two days for Rohan. Goals: 20 of 20 on the gate set, 0 wrong allows, at least 7 of the 10 held-out
account causes matched, 0 harmful, and the V1 numbers no worse.

**My thought.** Reading the wrong customer's data, or a made-up cause, is worse than "not found".

| # | Question | Proposed answer |
|---|---|---|
| 1 | What would Rohan look at, in order? | The workspace, its plan and credits, its campaigns, the latest state of their senders, then recent warnings and errors in the logs. |
| 2 | Which tables? | All seven, only to read. `users` only to find the workspace. |
| 3 | Logs in Postgres or files? | A table in the account database: 90,280 lines, 38 MB with indexes. The read-only login then covers the logs too. |
| 4 | How is it kept read-only? | A database login that can only read. A write must fail in front of us. |
| 5 | What decides that a message is safe? | A gate, one model call on every message, that answers allow or refuse with one line of reason. |
| 6 | The gate times out or answers something else | Refuse. The V1 draft still runs, under a banner: "Account not checked", with the reason. |
| 7 | Small or strong model? | Try both on the 20 messages. Take the strong one unless the small one is also 20 of 20. |
| 8 | Target | 20 of 20. A wrong allow is the worse mistake. |
| 9 | One email, several workspaces | Show their names and plans, ask which one, and read nothing else until Meera picks. |
| 10 | Email not found | Say so. Never search for a similar email. Meera can correct it. |
| 11 | General agent or fixed queries? | Code first reads one fixed overview of the workspace. Then a general agent may look up a little more. See research.md, design B. |
| 12 | What if the ops notes are wrong? | They are. See dry-run.md. The spec names the source of each fact, and the agent does not read the notes. |
| 13 | Limits per investigation | 8 lookups, 3 model calls, 30 seconds, $0.02. Arithmetic in research.md. |
| 14 | A limit is reached | "Stopped at the limit", what was checked, what was found, what was not checked. Needs stays "account", confidence "not sure". |
| 15 | One finding on screen | One sentence, plus its evidence: the table row, or the log line with its time. A click shows it raw. |
| 16 | Personal data in evidence | Meera sees it. The model and the traces get it masked. |
| 17 | New check | Every finding must cite a row or line that was read in this investigation. |
| 18 | Worth it? | Yes. About $0.003 to $0.02 each. About 60 account conversations in this export come to about $1 at most, against two days of waiting each. |

Two rules the workbook does not ask for:

- **The workspace is fixed in code.** The read-only login can read all 120 customers. So the agent never writes its
  own SQL: each lookup takes a few choices, and the code adds the workspace. A tricked agent then still cannot read
  another customer's data.
- **Who is asking.** Meera pastes a message and the customer's email. The email decides the workspace; a company name
  inside the message does not (G-06 in the gate set tries exactly that).
