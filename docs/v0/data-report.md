# V0 data report

| What | Number |
|---|---|
| Conversations | 300 (150 Slack, 100 email, 50 calls) |
| Rung split | kb 112 (37%), account 59 (20%), bug 30 (10%), ops 99 (33%) |
| Agreement with the answer key | 299 of 300 (99.7%), scored by Richard on 2026-12-24 |
| Held out / ingest set | 50 / 250, zero overlap by id and by link |
| Fact rows | 81 confirmed, 9 unconfirmed |

## How the labels were made
The agent read each question and reply and labelled it directly. No worker model ran and nothing was spent.
Two biases to know about: the README's expected mix was already known, and the reply shows who solved the
case, which the assistant will not have. 19 labels are marked `unsure` in rungs.jsonl.
The ten sample labels the workbook asks Richard to check first were not checked by him.

- Several problems in one conversation: 74, counted by reading (see the next section). The first estimate, about 49, came
  from a word pattern and was too low.
- Very vague opening message: about 16 (counted by a word pattern)

## Separate problems
One label per conversation hides the second question. On 2026-12-26 the agent split all 300 by reading them. The rule was
committed before the count: [problems-rule.md](problems-rule.md). The split is in [problems.jsonl](problems.jsonl), and
`python docs/v0/count_problems.py` prints the numbers.

| What | Number |
|---|---|
| Separate problems | 376 in 300 conversations |
| Conversations with several | 74 (24.7%): 72 with two, 2 with three |
| Problem split | kb 172 (45.7%), ops 109 (29.0%), account 61 (16.2%), bug 34 (9.0%) |
| Finer count | 412 problems, several in 95 conversations (31.7%) |

- The finer count also splits questions on one topic, such as "how long is the trial, and do I need a card?". The gap
  between 376 and 412 comes from the rule alone, so totals from two people compare only if their rules match.
- What it changes: of the 76 extra problems, 60 are help questions. Help questions are 37% of the main labels but 46% of
  all problems, and 37 of the 74 mixed conversations pair a help question with an account look-up or a job for a person.
- Second reader: gpt-oss-120b split 60 random conversations, none held out, with the same rule and without seeing this
  split. It found the same number of problems in 56 of 60 (68 in total, against 71 here). Where the number matched, all
  labels matched in 42 of 56. Nothing was changed afterwards. This is agreement between two models, not accuracy: the
  answer key has no split to score against.
- The main problem keeps its label from rungs.jsonl, with the biases above. The other labels were never scored.
- The 50 held-out conversations were split from conversations.jsonl, like their labels, and are marked `held_out`. They
  hold 66 of the 376 problems. Nothing in the app or its scoring reads this file, and it must stay out of tuning.

## Score against the answer key
Richard ran docs/v0/score.py on 2026-12-24 and shared only its totals. It compared 300, found no unmatched ids, and
skipped 10 lines of the key that hold none of the four rungs.

| True rung | Right | Labelled kb | account | bug | ops |
|---|---|---|---|---|---|
| kb | 111 of 111 | 111 | 0 | 0 | 0 |
| account | 59 of 59 | 0 | 59 | 0 | 0 |
| bug | 30 of 30 | 0 | 0 | 30 | 0 |
| ops | 99 of 100 | 1 | 0 | 0 | 99 |

This says how well the labels sort the data, not how well the assistant sorts a new message. The labels were made with
the staff reply in view, which shows who solved the case. The assistant sees only the question.

## Examples per rung

**kb**
- C-0005: Names with accents look like weird symbols after importing my CSV; its not working.
- C-0030: Where is the HubSpot integration? I'm on Starter and can't find it in Settings.
- C-0056: Where do I add my LinkedIn account, is it safe, and why does the connect window close immediately?

**account**
- C-0037: I uploaded a CSV to my campaign and it shows 0 leads with no error message. What happened?
- C-0155: All my campaigns are paused and the Resume buttons are greyed out, it says subscription inactive. Why?
- C-0211: Credits look wrong for Northwind EMEA: balance is 212 and we had about 3000 on Monday.

**bug**
- C-0065: Every reply in my Inbox shows twice since I reconnected Gmail. Its not working??
- C-0164: CRM got campaign_ended twice and LinkedIn leads come with an empty email.

**ops**
- C-0018: I keep trying to downgrade Growth to Starter and Billing says I have too many senders. Can you do it?
- C-0063: We need 3 more seats on Growth.
- C-0110: I created two workspaces by mistake and the campaigns are split. Can they be merged? Also where do I find invoices?

## Parsing the raw exports

| Compared with environment/conversations.jsonl | Result |
|---|---|
| Matched by link | 300 of 300, none missing, none extra |
| Same number of messages | 300 of 300 |
| Same "solved" value | 213 of 300; 59 of the rest are threads the parser left as "unknown" |
| Question wording differs a lot | 269; the normalised file holds a tidy one-line summary, the parser kept raw text |
| Reply wording differs a lot | 114; the parser kept one staff message, the normalised file joins several |

Surprises in the raw data: 289 Slack replies sit in a different day's file from their parent; 101 Slack posts
are "joined the channel" and 4 are staff announcements; 6 real questions are in #general; emails quote the
whole thread again; calls open with small talk.

docs/v0/conversations.jsonl is the normalised file, because its questions, replies and "solved" are better.

## Something V2 needs
Several staff replies from October on already say that the Senders page status stopped updating on 2026-10-01.
docs/internal/ops-notes.md still says to trust it.
