# My answers

Step 70. The agent drafted these answers from the project's numbers. Richard read them on 2026-12-24 and adopted them as
their own: "these are exactly what I wanted to say".

**1. Why was V1 the knowledge base and not the bug fixer? What split would have changed your first rung?**
Numbers: kb 37%, ops 33%, account 20%, bug 10% of 300 conversations (the agent's own labels; 299 of 300 match the answer key).

37% of the 300 messages could be answered from the help docs, and only 10% were real bugs. Help answers are also cheap
and safe, because a person still sends every reply. If bugs had been the biggest group, I would have looked at starting
there.

**2. Why did you lock away the 50 before storing anything? What would your results have looked like if you had not?**
Numbers: 50 held out, 250 left, 0 overlap at every ingest.

They're the exam. If the assistant had already stored the answers, it could have copied them, and my score would have
looked great but meant nothing. So 50 were kept out and only the other 250 were used.

**3. Where did you decide against the numbers?**
Look at: Slack is built before any number has earned it, and all four V3 ideas were chosen although the workbook says to skip one.

I chose to build all four version 3 ideas, although the course says to skip one. I also had the Slack bot built before
any score had earned it. I wanted the complete product, but it left me with more to test.

**4. Why are the facts in every prompt, and why only confirmed ones? Use the $99 price.**
Numbers: 8 old texts disagreed with the facts, 4 of them say $99. Nine rows are still unconfirmed.

Growth now costs $129, but four old replies still say $99. Without the confirmed fact, the assistant could copy the old
price. An unconfirmed fact could spread a mistake to many customers.

**5. Which of your five checks caught the most, and which bad answer can no check catch?**
Numbers: all 3 harmful drafts of the first score passed the five checks. A sixth check reads each sentence now.

The exact-quote check: it found 10 of the 11 problems in first drafts. But all 3 harmful replies passed all five checks,
because simple rules can't tell whether a claim about a customer's account is true.

**6. Why is read-only a database role and not a line in the prompt?**
Numbers: the gate got 20 of 20. An insert, an update and a delete each failed with "permission denied".

A prompt is a request, and an AI can ignore or be tricked out of it. The database simply refuses. We tried to add, change
and delete data, and each one failed with "permission denied".

**7. What did the V2 dry run catch before a line of code was written? Tell the `senders.status` story.**
Numbers: the column stopped changing on 2026-10-01 and is wrong for 94 of 259 senders.

The internal notes said to trust the sender's status column. But it stopped updating on 1 October and is wrong for 94 of
259 senders. It said "connected" for a sender that wasn't. So the assistant reads the latest logs instead, and we found
this before writing any code.

**8. Why is there still no Slack bot that answers customers, or what number earned it?**
Numbers: the bar is 300 drafts, 0 harmful, under 10% edited. The Results page shows how far it is.

It hasn't earned it. My bar is 300 drafts, 0 harmful, and under 10% edited. The first test had 3 harmful replies out of
50, so a person still sends everything.

## Three lines for the review

- Where I steered hardest: staying on free plans and building all four version 3 ideas.
- Where the agent surprised me: harmful replies could pass every check.
- The one decision I am least sure about: building so much before the scores were in.
