# V3: four additions

**Approved by Richard on 2026-12-24**, in the thread, with the words "I agree with all".

Richard chose all four candidates on 2026-12-24. The workbook asks to skip at least one; two of these are therefore cut to
what can be tested honestly now. Every V1 and V2 requirement stays.

**Outcome.** A fix that Meera makes once stays fixed, a change that makes drafts worse is stopped before it is live, Rohan
gets a bug report he can act on, and nobody has to guess whether the assistant may answer alone.

## 1. Learning from Meera's edits

- V3-1: A reply that Meera changed, or a "bad draft" with a reason, becomes one proposal: the old text, the new text, the
  conversation it came from, and why. A changed greeting or comma makes none.
- V3-2: A proposal can add or replace a card. It can never change `kb/facts.md`. If it disagrees with a confirmed fact,
  it says "contradicts" and shows both texts.
- V3-3: Nothing is stored in the knowledge base until a person accepts it. Accepting stores the card at once and keeps
  the old one, so it can be undone.
- V3-4: Emails, phone numbers and promises are cut from every proposal, and the held-out check runs on each one.
- V3-5: One button looks for contradictions between the cards and the facts.

## 2. A score before every change

- V3-6: A pull request that changes a prompt, a model, a check or the facts runs 10 practice cases before and after, and
  shows both in the pull request. Other pull requests run only the tests.
- V3-7: It fails when a draft is harmful, shows a price that is not a confirmed fact, or makes a promise. Fewer right
  answers only warns.
- V3-8: It never reads the held-out cases. The key is in GitHub's own secrets, put there by Richard.
- V3-9: When the provider's limit is used up it says "not scored", never "passed".

## 3. Bug reports Rohan can act on

- V3-10: For a bug, the app writes a report for Rohan: what the customer sees, since when, the log lines that show it,
  how many workspaces have the same error, and what is still unknown. Each claim names its log line.
- V3-11: No patch is written. Larkline's code is not here, so nobody could test one.

## 4. Slack, only when the numbers allow it

- V3-12: The Results page shows the bar for answering alone: 0 harmful in the last 300 drafts, fewer than 1 in 10 edited,
  kb questions only, high confidence, every check passed. It says how far away each number is.
- V3-13: The bot works only in a test Slack workspace. It puts its draft in a private channel for Meera. It sends to a
  customer channel only when the bar is met **and** Richard has turned it on. Both start as "no".

## Not in V3

Changing facts or cards without a person, patches, a real customer Slack, scores on the held-out cases in pull requests.

## Done when

1. The search for contradictions finds the three planted ones: trial 14 or 7 days, Starter 2 or 3 seats, credit rollover.
2. An edited reply makes a proposal; accepted, the next draft uses it; undone, it does not. Rejected, nothing changes.
3. A pull request that puts $99 into the facts on purpose fails.
4. A bug report from the practice cases names only log lines that exist.
5. With the bar not met, no setting makes the bot answer a customer channel.
6. The gate, the account cases and the 50 are no worse than in V2.

## Tasks

| # | Task | You will see | Your review | Needs from you |
|---|---|---|---|---|
| 1 | Proposals from edits (this is Q-T7) | A changed reply becomes a proposal | yes | |
| 2 | Accept, reject and undo | The next draft uses an accepted card | yes | |
| 3 | Find contradictions | The three planted ones, side by side | no | |
| 4 | Score on pull requests | A table in a pull request, and the $99 one failing | yes | a Groq key in GitHub's secrets |
| 5 | Bug reports | A report for one practice bug | yes | the account data on Neon |
| 6 | The bar for answering alone | Four numbers on the Results page | no | |
| 7 | The bot in a test Slack | A draft in a private test channel | yes | a new Slack workspace and its app token |
| 8 | Final scores | The last column of `docs/results-all.md` | yes | |
