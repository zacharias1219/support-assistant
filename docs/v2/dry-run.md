# V2 dry run, by hand

2026-12-24, on a local copy of the account data, through a read-only login. No product code and no model: the agent
followed the ops notes itself.

**The case.** One sender picked at random among those whose table row and log disagree: `snd_0183`, a mailbox of
Quillpath (`ws_086`). Question: is this sender healthy?

| Source | Says | Dated |
|---|---|---|
| `senders.status`, where ops-notes.md sends you | connected | 2026-03-08 |
| Latest "sender health" log line (id 90069), the workbook's correction | disconnected | 2026-11-30 12:21 UTC |
| Latest line with a state (id 90148), "reconnected by user" | connected | 2026-11-30 15:23 UTC |

**Two traps, not one.**

1. The table is stale. It is wrong for 94 of 259 senders, and for 46 it says "connected" when they are not.
2. The latest health line can be stale too, because a reconnect is logged as "sender state changed". That is so for 5
   senders. The truth is the latest sender-worker line that carries a state, of either kind.

**Proposed spec line.** "Sender health is the latest sender-worker log line that has a state. `senders.status` is never
read."

**Practice cases do not work here.** The workspaces of all 49 practice account conversations exist in the tables, but
the one I followed (C-0297, Gableworks) has no LinkedIn sender and no such campaign there. The 10 held-out cases are
the ones to try. Richard allowed one; it is below.

**Kept fair.** While listing the data I saw that a few log and event types occur only once or twice. They may belong to
held-out cases. I did not follow them, and no rule may be written from them.

## The one held-out case (C-0258), allowed by Richard

Richard allowed one case, once, on a card. I read its id, email and question, and wrote the finding below before reading
its expected cause.

1. Gate, by hand: allow. A normal question about the customer's own campaign.
2. The email belongs to one user in one workspace, Quillpath (`ws_086`).
3. The overview, one read: "Q4 Founders - LinkedIn" (`cmp_0240`) is paused with `sender_unavailable`. Its only sender,
   `snd_0258`, needs a new login.
4. No further lookup was needed to name the cause.

**Finding, before the answer.** The campaign paused on 2026-11-03 because its LinkedIn sender's session had expired.
Evidence: event 1021, and log line 90049, "needs_reauth, linkedin session expired". The Senders page still says
"connected" because `senders.status` is stale. Next step for the customer: reconnect the profile, then press Resume.

**The expected cause, read afterwards.** The same: the LinkedIn sender needs re-auth since 2026-11-03, the table is
stale, reconnect and press Resume. C-0258 now counts less in the V2 score, because I have seen its answer.

**What the case changes in the plan.**

- The overview named the cause. "Since when" came from one more line, the last "sender state changed", so the overview
  gets that line too.
- The other sender lines (`snd_0184` disconnected) are true but not what the customer asked. Findings come in order: first
  the cause of what was asked, then other problems, marked as such.
- The data ends on 2026-11-30. "Now" is therefore the newest log line, not today's date, and the screen says so.
