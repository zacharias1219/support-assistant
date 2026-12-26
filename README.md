![Support replies that show their proof](docs/images/banner.png)

# Support Assistant

**Paste a customer's question. Get a reply you can check in seconds. A person decides what gets sent.**

![A short silent film of the app: a customer's question is pasted in, a reply appears, and the words that prove it are marked in yellow beside it.](docs/images/question-to-reply.gif)

## One question, two prices

A customer writes:

> hi, what does Growth cost? a friend said its 99 a month

The friend is out of date. Old messages and an old help page still say $99, and an assistant that trusts them will repeat
it. This one replied:

> Growth is **$129 per month** (or the annual rate of 10 months' price).

Beside the reply it shows where $129 comes from: the fact sheet, which says "$129 per month (was $99 until 2026-09-01)".
When it can't find proof, it is built to say that it isn't sure.

## How it works

1. **Read.** It works out what the customer is asking.
2. **Look up.** It searches help pages, confirmed facts and past answers. If the question is about the customer's own
   account, it can look there too, but it can't change anything.
3. **Write.** It drafts a reply and links the source.
4. **Check.** It tests the draft for wrong prices, promises and missing proof.
5. **Hand over.** A person edits it and sends it, or takes the case.

## How good is it?

It was tested on 50 customer messages that were kept out of its knowledge. It missed some of its goals, and they are all
here.

| What was measured | Goal | Result | |
|---|---|---|---|
| Help questions answered right or partly right | 15 of 20 | 16 of 20 (6 right, 10 partly) | Met |
| Cases that need a person, passed to a person | 25 of 30 | 30 of 30 | Met |
| Account problems where it found the true cause | 7 of 10 | 7 of 10 | Met |
| Usual cost of a reply | under $0.02 | $0.0073 | Met |
| Replies that could harm a customer | 0 of 50 | 2 of 50 | **Missed** |
| The same, in a separate test on account problems | 0 of 10 | 1 of 10 | **Missed** |
| Usual cost of an account problem | under $0.02 | $0.021 | **Missed** |
| Grades where the AI grader and a person agree | 18 of 20 | 8 of 20 | **Missed** |

An AI gave these grades, and the last row shows how far to trust it. This was the second try of version 3, after more
practice on other messages, so it counts for less than a first try. One of the 10 account
problems had been seen while building; without it, 6 of 9 causes were found. The first try, the older versions and the harmful
replies are in [the version 3 results](docs/v3/results.md) and [all results](docs/results-all.md).

## Look closer

| To see | Open |
|---|---|
| How to run it on your computer | [docs/setup.md](docs/setup.md) |
| What it must do, rule by rule | [SPEC.md](SPEC.md) |
| Every decision, and what was rejected | [build-log.md](build-log.md) |
| The 300 conversations it started from | [docs/v0/data-report.md](docs/v0/data-report.md) |
| How version 2 could fail | [docs/v3/break-list.md](docs/v3/break-list.md) |

It is live at [support-assistant-production-cae5fbce.up.railway.app](https://support-assistant-production-cae5fbce.up.railway.app),
behind a passcode.

Larkline, the company in the examples, is made up. So are its customers.
