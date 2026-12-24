# Why the others are skipped

DRAFT by the agent, for Richard to change. It holds only if Richard picks (a).

**(b) Eval on every prompt change.** It would show whether each of the 13 changes so far helped. Skipped, because on
Groq's free limit one run takes most of a day, so every pull request would wait. Build it when a run takes under 10
minutes. Until then the same command is run by hand.

**(c) The bug-fix agent.** It would shorten the wait for the 10% of conversations that are bugs. Skipped, because
Larkline's code is not here: an agent could write a patch, but nobody could run it. Build it when there is a repository
with tests, and Rohan agrees to review.

**(d) The Slack bot.** It would take the simplest replies off Meera's desk. Skipped, because 3 of 50 drafts were
harmful, and 4 of the 25 that sounded sure were wrong. Build it when there are 0 harmful drafts in 300 in a row and
Meera edits fewer than 1 in 10, and then only for kb questions with high confidence.
