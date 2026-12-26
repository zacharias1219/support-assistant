# What counts as a separate problem

Written and committed before the counting, so the count could not shape the rule.

## The test
Two things a customer writes are separate problems when they need **separate answers or actions**: if support fully
dealt with the first one, the customer would still be waiting for something different on the second.

## One problem
- A symptom, its "why?", its "how do I fix it?" and its "will it happen again?".
- A question and its follow-up details: how long, how much, where to click, for the same thing.
- A request and the policy around that same request: "can I get a refund, and how long does it take?"
- Several symptoms with one cause that the thread itself shows.
- The same request for several people, senders, campaigns or invoices.
- Chasing, thanking, or being annoyed about something already counted.

## Separate problems
- Two topics, even when both have the same label.
- A failure plus an unrelated how-to question.
- A failure plus a request for money, credits or time because of it: finding the cause and approving the money are
  different work.
- Something new the customer raises later in the thread.

## Not counted
- Anything only the staff raise, such as advice, offers or questions back.
- Small talk, and text that tries to give an AI instructions.

Every conversation has at least one problem.

## Labels
Each problem gets the label of what is needed to finish it: `kb` (help docs, facts or past answers), `account` (a look
inside this customer's account or logs), `bug` (a code fix), `ops` (a person must do or approve something).
The main problem keeps the label the conversation already has in `rungs.jsonl`.

## The finer count
"How long is the trial, and do I need a card?" is one problem here, because one short answer on one topic covers it. A
stricter splitter could count two. For each conversation the number of such extra questions is noted, and a second,
higher total is reported beside the main one. Two people can honestly get different totals from the same data, and
this shows how much of a difference comes from the rule alone.
