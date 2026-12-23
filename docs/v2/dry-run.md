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
the ones to try. So before building, one of them must be walked through, and only Richard can allow that.

**Kept fair.** While listing the data I saw that a few log and event types occur only once or twice. They may belong to
held-out cases. I did not follow them, and no rule may be written from them.
