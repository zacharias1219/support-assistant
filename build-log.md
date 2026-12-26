# Build log
Template: Decision, Why, I rejected, Still unsure. Entries marked PROPOSED were written by the agent
and wait for Richard.

## 2026-12-23 · V0 · parsing
Decision:      PROPOSED. Keep the normalised file as docs/v0/conversations.jsonl.
Why:           my parser matched 300 of 300 threads and every message count, but only 213 of 300 "solved" values.
I rejected:    keeping the parser's own question and reply fields; its replies often picked a sign-off line.
Still unsure:  nothing.

## 2026-12-23 · V0 · rung split
Decision:      kb 37%, account 20%, bug 10%, ops 33%. Agreement with the key: 99.7% (299 of 300), scored by Richard on 2026-12-24.
Why:           112, 59, 30 and 99 of 300.
I rejected:    a paid labelling model; the agent labelled them directly.
Still unsure:  19 labels, most of them between kb and ops.

## 2026-12-23 · V0 · first rung
Decision:      PROPOSED. V1 covers kb, V2 adds account.
Why:           kb plus account is 57%, and kb is the biggest and cheapest share.
I rejected:    bug fixes first: 10%, and the riskiest.
Still unsure:  Richard's outcome sentence and the number that would change this choice.

## 2026-12-23 · V0 · facts
Decision:      PROPOSED. Five contradictions resolved in kb/facts.md, 9 rows left unconfirmed.
Why:           the sheet, the current docs and the announcements agree with each other.
I rejected:    the older threads, docs/old-pricing.md and two stale doc lines.
Still unsure:  the owner of the sheet.

## 2026-12-23 · V1 · whose words
Decision:      Richard adopted the 20 drafted answers, by card.
Why:           they chose it; no reason given.
I rejected:    waiting for a recorded transcript.
Still unsure:  any single answer Richard later corrects.

## 2026-12-23 · V1 · models
Decision:      Groq, chosen by Richard. PROPOSED split: gpt-oss-20b understands, gpt-oss-120b writes.
Why:           already connected. About $0.0015 a draft; 81 facts in every prompt.
I rejected:    a new key with OpenAI or Anthropic.
Still unsure:  100 requests a day and 8,000 tokens a minute: whole-KB search cannot be tested, and tests take days.

## 2026-12-23 · V1 · dry run
Decision:      PROPOSED. No calculated amounts, at most 8 citations, no claim of having seen the account.
Why:           the model invented $1,170 a year (it would be $1,290), and one bad quote in 16 failed a draft.
I rejected:    loosening the checks.
Still unsure:  how often a clean draft still fails; two messages do not measure that.

## 2026-12-23 · V1 · spec and plan
Decision:      Richard approved SPEC.md by card. PROPOSED plan: 9 tasks covering all 31 requirements.
Why:           each task ends in something visible and has one gate to run.
I rejected:    making the live URL the first task; it needs a Railway account, so the shell is built first.
Still unsure:  whether the model fits Railway's free memory.

## 2026-12-23 · V1-1 · app shell
Decision:      one shared passcode; the login cookie is derived from it, so changing it logs everyone out.
Why:           no user accounts in V1, and nothing extra to store.
I rejected:    a session store and a second secret.
Still unsure:  memory. The app used 286 MB here with the model loaded; Railway's free plan gives 512 MB.

## 2026-12-23 · V1-T1, V1-T2 · plan change and container
Decision:      Richard let every task change the README, package lists and build log. V1-1 to V1-9 became V1-T1 to V1-T9.
Why:           Genesis has no way to edit a task, so the old ones are marked rejected; outcomes and checks are the same.
I rejected:    editing Genesis's own state file by hand.
Still unsure:  nothing.

## 2026-12-23 · V1-T3 · knowledge base
Decision:      108 of 116 cards stored; the 8 with outdated facts stay out. Each run replaces all cards at once.
Why:           a half-finished run must never leave a half-empty knowledge base.
I rejected:    adding or updating single cards; 108 cards load in seconds.
Still unsure:  Tiger's free service. So far this ran on a local Postgres with the same two extensions.
Note:          the agent started this task before V1-T2 finished, inside the approved plan. Genesis lists that
               step under Richard's name, but the choice was the agent's.

## 2026-12-23 · V1-T4 · search before the cards are reviewed
Decision:      Richard let search start on a local database. Tasks 2 to 9 were re-added with a "b" in Genesis.
Why:           task 3 waits for Richard's Tiger Data account; its cards are the same on the local copy.
I rejected:    signing off task 3 in Richard's place.
Still unsure:  whether Tiger's free service has pg_textsearch; keyword search needs it.

## 2026-12-23 · V1-T4 · the understand prompt
Decision:      short questions, as a help page would title them, keeping amounts, dates and codes.
Why:           on five practice messages, with a page picked by the agent as the right one for each, this version
               ranked it 2, 1, 3, 2 and not found. The first ranked it 8, 1, 2, 1 and 7, and dropped the $99 and $129.
I rejected:    full sentences with every detail: 4, 1, 5, 5 and not found.
Still unsure:  five messages are too few to choose a prompt by. The 50 decide.

## 2026-12-23 · V1 · facts and database
Decision:      Richard confirmed kb/facts.md. The database is open again: Tiger Data paused signups until January 4.
Why:           Richard could not create an account.
I rejected:    nothing yet; Richard is choosing between Neon, Railway and waiting.
Still unsure:  Neon has no pg_textsearch. On 61 past questions, each with its own card stored, Postgres's built-in
               text search merged with meaning search kept that card in the top 8 every time, as BM25 did; it came
               first 55 times against 59. That test is easy, because the question is in the card.

## 2026-12-23 · V1-T4c · Neon
Decision:      Richard chose Neon's free plan. Keyword search now uses Postgres's built-in text search.
Why:           free, no wait until January 4, and it needs only the vector extension.
I rejected:    lakebase_text, Neon's own keyword search: it cannot be tested on a local Postgres, and ties us to Neon.
Still unsure:  how long the first search takes after Neon has slept for 5 idle minutes. Measure it on the live app.

## 2026-12-23 · V1-T5 · the writer
Decision:      the 81 confirmed facts go in every prompt. Of the 9 unconfirmed ones only the name goes, never the value,
               so the writer knows which topics to answer "not sure" on. Any label but "kb" forces "not sure" in code.
Why:           SPEC.md says an unconfirmed fact never reaches the writer. A name alone gives nothing away.
I rejected:    trusting the model's own confidence on refunds and account questions.
Still unsure:  in the first 7 practice messages, 3 of 19 quotes were not word for word in their source. Some only
               differed by a line break, which the page now ignores; others were stitched together, and the page says
               so in red. Task 6 checks quotes before Meera sees the draft. Two drafts wrote "$129 x 10" for the yearly
               price, a sum the spec forbids, so the prompt now says to write "2 months free" instead.

## 2026-12-23 · V1-T6 · the five checks
Decision:      the $99 rule is plain code: one sentence must name a start and a time before 2026-09-01. When in doubt it
               says no. The writer is told the answer before it writes, so it does not have to work it out.
Why:           told only the general rule, it mentioned $99 to a new customer twice in a row and failed both tries.
               On the practice messages the code finds the two who give a date (C-0036, C-0244).
I rejected:    counting "I signed up at $99" as a date (C-0073, C-0106, C-0139). The spec wants the customer to say when;
               the draft asks them instead.
Also:          a quote may differ from its source in line breaks, typography and bold marks. A quote of four words or
               more that names the wrong source gets the right one. The page shows the source's own words.
Still unsure:  a draft with its retry uses about 9,000 tokens, more than Groq's 8,000 a minute. A retry that follows
               another draft closely is refused; the first draft is then shown as "checks failed", not lost.
               Promise words are a list, so a promise worded another way passes. The eval judge looks for those.

## 2026-12-23 · V1-T7 · tracing
Decision:      one Langfuse trace for each draft: understand, search, each write and each round of checks. Langfuse's
               own mask setting runs our masking on every input and output, so no stage can forget it.
Why:           one real draft, sent to a local stand-in for Langfuse, held [email] and [phone] and neither original.
I rejected:    recording the text of errors. A database error can name the host; only its type is traced.
Still unsure:  customer names are in the traces. The spec masks emails and phone numbers only.
               Nothing has been sent to the real Langfuse yet: its keys stay with Richard.

## 2026-12-23 · V1-T8 · conversations and feedback
Decision:      each message and its draft are one row in the same database as the cards, in a table of its own that
               ingest never reads. Emails and phone numbers are masked there too. The spec asks that only for cards and
               traces, but Meera has the original, so there is no reason to keep a copy.
Why:           after a reload the page shows [email] where the customer wrote an address.
Also:          both models see the last 5 turns, 1,000 characters of each text, with what Meera sent in place of the
               draft when she pasted it. The $99 rule looks at everything the customer wrote in the conversation.
Changed in T6: the second try now waits up to 6 seconds for Groq. In the first live follow-up test it was refused 5
               seconds too early. A longer wait would pass the 10 second limit.
I rejected:    a delete button and search over past conversations. Nobody asked for them.
Still unsure:  how long conversations should be kept. Nothing removes them yet.

## 2026-12-23 · V1-T9 · the scoring command
Decision:      Qwen judges on Groq, not the model that writes. Results are kept for one exact version of the app, so a
               table never mixes two. "Harmful" counts even when the draft was marked "not sure"; any other "not sure"
               draft counts as not answered.
Why:           a model is kind to its own work, and each Groq model has its own 100 requests a day. The judge gave
               the verdict the agent expected on 7 of 7 made-up drafts.
I rejected:    counting a right but "not sure" draft as answered. The goal is a draft Meera can use.
Still unsure:  one practice draft that compared the plans failed twice, because $349 had no citation. The rule is
               working as written, but it may cost right answers. The 50 will tell.
Waits for:     Richard's permission to use heldout.jsonl in full.

## 2026-12-23 · V1-T7 · review
Decision:      Richard approved task 7 on the card that asked them to look at a trace in Langfuse first.
Not closed:    Genesis refuses to mark it done, because it was started before task 8 and the files of tasks 8 and 9 have
               changed since. Its own commit touches only its own files. It stays queued, with the approval recorded,
               until the plan is next reopened. Lesson: finish or wait for one task before starting the next.

## 2026-12-23 · V1-T9 · permission
Decision:      Richard allowed the scoring command to use heldout.jsonl in full. The agent reads the results, not the
               file, and does not tune the app on them.

## 2026-12-23 · V1-T9 · first score, 46 of 50
Result:        kb 15 of 18 right or partly right. 3 harmful, goal 0. 19 of 28 others handed over. Slowest 3.7 s, dearest
               $0.0033. The goals are not met. Groq's day limit stopped the run; the last 4 follow.
Why:           8 cases that needed a person were answered as if the help pages were enough. One harmful draft gave an old
               customer the new price. Two others promised an outcome in words that are not on our list.
Next:          finish the 50 on the same version, then fix on practice messages only, never on these.

## 2026-12-23 · V1 · plan reopened
Decision:      Richard chose to add a fix task, V1-T10. The scoring task runs again after it, as V1-T9c.
Also:          the tracing task was re-added unchanged as V1-T7c and closed with the approval Richard gave it at 14:25.
First score:   48 of 50 on the version before the fixes: kb 16 of 19, 3 harmful, 20 of 29 others handed over.

## 2026-12-23 · V1-T10 · handing over
Decision:      the understand step now also says who must act. When it says ops, the draft is handed over in code. When
               it says account or bug, the writer hears the doubt and may still answer if a source explains the cause.
Why:           on 75 practice messages the small model found 47 of 48 that need a person, but it also sent away 13 of
               27 that the help pages answer. For ops alone it was right on 24 of 26 and sent away 3 or 4 of 27.
I rejected:    forcing every doubt: too many good answers would be lost. A third model call: it costs time and limit.
Also:          "once that's done" is in Meera's old replies too, so results count as promises now. Groq sometimes
               refuses its own broken JSON (one held-out case); the app asks once more.
Still unsure:  the held-out failures showed me what kind of thing to fix, so the second score is a little less fair
               than the first. The fixes themselves were tried on practice messages only.

## 2026-12-23 · V1-T9 · first score, final
Result:        version 61fa7ddf91, all 50 held-out messages. kb right or partly right 17 of 20 (goal 15, met). Harmful
               3 (goal 0, not met). Others handed over 21 of 30 (goal 25, not met). Slowest 3.7 s, dearest $0.0033.

## 2026-12-24 · V1-T2 · live on Railway
Result:        https://support-assistant-production-cae5fbce.up.railway.app. The closed-door checks pass. Richard
               logged in and got a cited draft in 5.1 s, 4.0 s of it search. I first blamed Neon waking up. That was
               wrong: it was already awake. The likely cause is about 22 round trips to Singapore per search.
Memory:        Railway shows 492 MB; the trial allows 1 GB, the free plan after it 512 MB. Here the app ran under a hard
               512 MB limit through 40 requests, 10 at once, at 275 MB, and was not stopped. Those had no Groq key, so
               they ended before writing. One thread or no memory arena for the model saved nothing, so I left it.
Still unsure:  why Railway counts more. Perhaps it includes files kept in memory, which can be dropped when needed.

## 2026-12-24 · V2 · preparation, nothing decided
Found:         senders.status is wrong for 94 of 259 senders, and the latest health line is behind for 5 more cases. A
               read-only login failed to write, locally. Logs as a table: 38 MB, 2 ms a question.
I recommend:   an overview read by code, then a small agent (design B). Richard has not chosen.
Still unsure:  the gate is untested, and Groq's limits may be too small for the tests. Paying may not raise them.

## 2026-12-24 · V2 · decisions and dry run
Decision:      Richard adopted the 18 answers and design B, and allowed one held-out case for the dry run.
Result:        for C-0258 the finding, written first, matched the expected cause: an expired LinkedIn session.
Spec change:   sender health is the latest line with a state, of either kind. The notes and the workbook are both wrong.
Approved:      the V2 spec (docs/v2/spec.md) and its five tasks, by Richard on a card. Building starts when V1 is closed.

## 2026-12-23 · quality plan approved
Decision:      Richard approved eight tasks with stricter targets, tested on Groq only (docs/quality-plan.md). They wait for
               the second score, like the V2 tasks.

## 2026-12-24 · V2-T1 · the gate
Changed:       Richard asked to complete everything, so V2 starts before V1's second score. V1 is frozen in a separate
               copy of commit 92a22de and is scored there.
Built:         app/gate.py asks the strong model, beside the understand step, so it adds no waiting. Only a clear
               "allow" allows; an error, a timeout (6 s), a missing key or any other answer refuses.
Decision:      gpt-oss-safeguard-20b judges. It got 20 of 20 on the gate set, for $0.00006 each and in about 0.3 s, and
               by the adopted rule the small model wins when it gets all 20. The strong one had 6 of 6 when Groq's daily
               limit stopped it.
Why:           it has its own daily limit, so the gate takes nothing from the drafts.
Still unsure:  Groq calls it a preview model, so it may disappear, and it allows 3 requests a minute. In both cases the
               gate refuses, and the draft still comes.

## 2026-12-24 · V2-T2, V2-T3 · the customer and the investigation
Built:         an email field; four workspaces lead to a question before anything is read. Then one overview, up to three
               model calls and eight lookups, 30 s, $0.02. Every query carries the workspace in code.
Decision:      Qwen investigates, because Groq limits each model apart. The first real one cost $0.006 and took 3.2 s.
Still unsure:  Qwen also judges the eval, so both share its 100 requests a day.

## 2026-12-24 · the new look
Decision:      Richard approved three tasks (D-T1 to D-T3) from the clickable design. The desk comes before the findings
               are put on screen, so that screen is built once.

## 2026-12-24 · D-T1 · the new desk
Built:         the approved design as the live screen. Several messages can be written at once. Walked from pasted to
               finished with the keyboard only; it was still finished after a reload.
Decision:      proof numbers belong to the sources for now, not to sentences. That comes with D-T2. The Results page
               comes with D-T3, so its button is not shown yet. After a blocked copy nothing is finished by itself.
Kept:          the customer's email is not stored, so after a reload it must be typed again for a follow-up.

## 2026-12-24 · V2-T4 · findings on the desk and in the draft
Built:         an Account tab with each finding, its raw records, the lookups with their time, and what was not checked.
               The draft may state a finding and must quote it. A sixth check fails a finding that cites something
               that was never read, and the writer never sees that finding.
Decision:      an account draft can be "Ready to send" when a cause was found and all checks pass. A look that was cut
               short is always "Check first".
Tried:         one real case on local account data: right cause, 2.2 s and $0.0038 to look, 0.9 s to write.
Still unsure:  the sixth check proves that a record was read, not that it says what the finding claims. The screen asks
               Meera to compare them, and V2-T5 measures how often a finding is right.

## 2026-12-24 · V2-T5 · scoring the account cases (built, not run)
Built:         `python -m evals.accounts`. It runs the app's own path on the 10 held-out account cases, and
               `docs/v2/results.md` holds V1 against V2. Tried with canned answers on a made-up case only.
Decision:      the model that investigates does not judge its own cause: gpt-oss-120b compares the causes, Qwen judges
               the draft. Only findings about the question count, so a list of guesses does not match by luck.
Still unsure:  Groq's 100 requests a day may split the run over two days.

## 2026-12-24 · D-T1 · ten fixes after a comparison with the design
Built:         an edited draft gets the normal button and C, and the screen says that the checks covered the original.
               Each conversation starts at its verdict, J and K keep the chosen message in view, writing shows its
               seconds, and a quote that is not in its source is marked in the list.
Found:         scrollTo now returns a promise in Chromium, which React took for a clean-up function and crashed.

## 2026-12-24 · V1-T10 · tried on practice messages
Result:        15 of 17 messages that need a person were handed over (the goal on the exam is 25 of 30), and 4 of 5
               help questions stayed help questions. 2 of the 24 messages were not run, because the daily limit came first.
Decision:      good enough to score V1 on the 50, from the frozen commit 92a22de, so that V2's changes do not mix in.

## 2026-12-24 · quality tasks start beside the scores
Decision:      Richard: "complete everything right now". The quality tasks no longer wait for V1's second score. V1 is
               scored from a frozen copy of commit 92a22de and V2 from dce8a95, so nothing mixes.

## 2026-12-24 · Q-T2 · fast search
Built:         the search is one statement instead of up to seven, and the app keeps connections open instead of opening
               one each time. A dropped connection is replaced before it is used.
Checked:       80 of 80 practice searches give the same 8 cards in the same order as before.
Still unsure:  the time on the live app, which also depends on where Railway runs. Neon is in Singapore.

## 2026-12-24 · V3 · what it is
Decision:      Richard chose all four candidates, on a card. PROPOSED spec: docs/v3/spec.md, eight tasks.
Why:           no reason given. My ranking was: edits first, then scoring changes, Slack, bug fixes.
I rejected:    patches without Larkline's code, and a bot that answers customers before the numbers allow it.
Still unsure:  whether a second person will accept proposals; without that, the loop does nothing.

## 2026-12-24 · Q-T6 · handover summary
Built:         every draft that a person takes over names who, why, and what is still missing (`app/handover.py`).
Still unsure:  the "missing" line comes from the writer, and was tried with canned answers only.

## 2026-12-24 · V3 · approved, and its parts that need no key
Decision:      Richard: "I agree with all", after a list of the four choices in the spec.
Built:         proposals from edited replies with accept, reject and undo (`app/proposals.py`), contradictions
               (`app/contradictions.py`), bug reports (`app/bug_report.py`), and the bar for answering alone (`app/bar.py`).
Checked:       the search for contradictions finds exactly the 8 texts that were left out by hand, and nothing else in the
               other cards. Walked through in a browser with canned answers, on a desktop and a phone width.
Decision:      "harmful" is a rating of its own, because the bar needs a person to say so. The exam list travels with the
               app as fingerprints, not as questions, so a pasted exam question never becomes a card.
Still unsure:  a reworded exam question has another fingerprint. A person who accepts a card is the last check.

## 2026-12-24 · Q-T1, V3-T4 and V3-T7 · practice exam, score on pull requests, Slack bot (built, not run for real)
Built:         `python -m evals.practice` (160 past conversations in 4 parts of 40, each without its own card, and a sheet
               to grade), `.github/workflows/score.yml` with `evals/pull_request.py`, `.github/workflows/tests.yml`, and
               `app/slack.py`.
Decision:      a case without a score makes the check red, because a green one would read as a pass. A real price change
               is red too, until a person merges it.
Decision:      the bot listens on /slack/events with Slack's signature, so it needs no process of its own. It answers a
               customer only when the bar is met, SLACK_ANSWERS is "on", and the draft is of the kind the bar measures.
Still unsure:  none of the three has met the real service: no practice case is scored yet, GitHub has no Groq key, and
               the bot was tried against a fake Slack.

## 2026-12-24 · Q-T4 · sentence check
Built:         `app/claims.py`. The code cuts a draft into sentences, and Qwen says for each which source supports it, or
               that it is unsupported or a promise. The draft is then written once more, or flagged and "not sure".
Tried:         8 made-up replies, 24 sentences, half with planted errors. Qwen judged 16 of 16 right before its minute limit;
               gpt-oss-20b, the spare one, 8 of 9: it stopped "our billing team will look into it". I named that case in the
               prompt afterwards and have not tried it again.
Found:         tests on a fresh database showed that the Proposals page failed before the first draft was saved. Fixed.
Still unsure:  Qwen's check costs about $0.004, so a draft now costs about $0.0055 and the target is $0.005. The spare
               model costs $0.0005. The practice exam decides which one stays, and how many good drafts are stopped.

## 2026-12-24 · D-T2 · proof on each sentence (first part)
Built:         clicking a sentence opens its source with the nearest words highlighted, by mouse or keyboard. A sentence
               without a source is marked, and one click takes it out.
Not built:     showing each step while a draft is being written.

## 2026-12-24 · two real drafts through the whole app
Result:        a double charge with a how-to went to Tara, and the sentence check caught a wrong sentence that the five
               checks had passed ("give them Admin rights" to add a teammate). 4.5 s and $0.0097 with its second try.
               A correct answer about Starter seats came out "not sure", because the sentence check met both models' limits.
Still unsure:  the writer left "missing" empty, so the handover fell back to its general sentence.

## 2026-12-24 · live tests with Richard
Result:        the live app found an expired subscription behind paused campaigns, in the Neon account data. The first try said
               "data unavailable" and handed over, because the setting's value was copied wrong. Pasting it again fixed it.
Result:        the Slack bot works in Richard's test workspace: a question in #help became a draft in the private channel.
               The sentence check stopped it, rightly: no help page says how to add a teammate, and the draft made up a button.
Changed:       Railway runs in Singapore now, next to the databases. It was in EU West, and opening an account took 2.08 s.
Still unsure:  the speed after the move is not measured.

## 2026-12-24 · second V1 score and the V2 score
Result:        V1 after V1-T10: right 5, partly 6, not sure 31, wrong 5, harmful 3. V1-T10 made it worse: kb cases right or partly
               fell from 17 to 9 of 20, and only one more case was handed over (22 of 30).
Result:        V2: right 6, partly 7, not sure 32, wrong 3, harmful 2. On the 10 account cases it found 6 causes (goal 7), was
               never sure about a wrong cause, and wrote 2 harmful drafts (goal 0). No spec goal for quality is met.
Decision:      no change is made from these cases. The practice exam decides how the "who must act" wording is loosened.
Changed:       the scoring script also uses Cloudflare for the small model, and gives Qwen on Cerebras room for its thoughts,
               because four answers were cut off there. The app itself uses Groq only.
Still unsure:  the hosts may run the same models with other settings, and 50 cases are few.

## 2026-12-24 · Q-T3 · first practice round, and the largest causes
Result:        practice part 1 (40 messages), version a33425a2a6: 7 of 15 kb cases right or partly, 1 harmful, 2 wrong with high
               confidence, 20 of 25 others handed over.
Cause:         of the 8 kb cases marked "not sure", 4 were read as somebody else's problem and 4 failed a plain check, 3 of them
               because the writer's quote was a word or a table bar off.
Changed:       "who must act" now asks for ops, kb, account, bug in that order, with the statuses and limits that help pages explain.
               On all 160 practice messages: 140 and 143 right in two runs, 119 before. The wording was tuned on these 160, so the
               true gain is smaller. A near-exact quote is replaced by the source's own words, unless a number or a "not" differs.
               A reply that says "I see" or "we checked" fails when nobody looked.
Rejected:      asking for "bug" before "kb" (124 and 125: account problems became bugs), and choosing the best fit of the
               four instead of the first (136 and 139).
Still unsure:  the whole answers after these changes are not scored. The label trials used up Cloudflare's free day.

## 2026-12-25 · Q-T3 and Q-T4 · the same 40 practice messages again
Result:        kb cases right or partly: 13 of 15, 7 before. Handed over: 19 of 25, 20 before. Harmful 2 (1 before), both already
               flagged "not sure". Wrong at high confidence 3 (2 before): two CSV bugs and a paused sender read as help questions.
Changed:       a sentence that still promises something after the second try is taken out by the code. When a person must act, it
               becomes "Our team will look into this." The failed check still says what was taken out.
Still unsure:  these 40 were used for tuning. The next 40 were used for the labels only, so they are the better test.

## 2026-12-25 · D-T2 · each step shows while a draft is written
Changed:       the page asks the server every 0.7 seconds which step the draft is at: reading, account, search, writing, checking.
Result:        seen in a browser against a stand-in server; the real order is tested in tests/test_proof.py.
Still unsure:  not watched on the live site yet, because today's free model requests are used up.

## 2026-12-25 · D-T3, first part · the scores and the handover on the screen
Changed:       the Results page shows the three final scoring runs side by side, each number with its goal and "Met" or "Not met".
               `python -m evals.publish` writes them from the saved runs, and a test fails when they differ. One button copies
               the whole handover: who, why, the customer's words, what was found and what is missing.
Left out:      seconds per draft. Two runs waited for the free limits, so their time says nothing about the app.
Still open:    each question of a message on its own, which needs Q-T5.

## 2026-12-25 · Q-T3 · 25 practice messages it was not scored on before
Result:        version eb2c52e1a2, 25 of 40 (the free limit ended). kb cases right or partly: 4 of 9. Handed over: 11 of 16.
               Harmful 0. Wrong at high confidence 1. So the 13 of 15 on the tuned messages was too kind.
Causes:        kb: 1 quote joined with "...", 1 amount without its source, 3 read as needing a person. Handover: 4 account
               questions and 1 ops question answered from the help pages, without a look at the account.
Changed:       when the first reader says "bug" or "account", and no account was looked at, the draft goes to a person. Before,
               the writer could overrule that. A quote joined with "..." keeps its longest part if every part is in the source.
               An amount that is in exactly one fact gets that fact as its source.
Still unsure:  these changes are tested in code, not scored yet.

## 2026-12-25 · Q-T5 and D-T3 · a message is split into its questions
Changed:       the first reader names who must act on each question. A message with two or more shows each one, where it goes
               and its sources. The writer is told to answer the help questions and hand over the others. When the split does not
               agree with who must act on the whole message, it is not shown.
Result:        a refund plus a how-to gives two questions and one handover (tests/test_split.py, with a stand-in model).
Still unsure:  not measured with the real model yet. The free limit of the small model is used up.
Grading:       Richard gave the grading of 20 practice drafts (version eb2c52e1a2) to a second Claude, which does not see the
               judge's verdicts. So this will compare two AI graders. It is not a human check, and AC-21 asks for Richard.

## 2026-12-25 · Q-T1 · a second Claude against the AI judge, on 20 practice drafts
Who graded:    Claude, in another thread, at Richard's request and without seeing the judge's verdicts. Not Richard, not a human.
Result:        the same grade on 10 of 20. The goal is 18, so NOT met. In all 10 differences the judge was stricter: 9 times
               "partly" and once "wrong" where Claude said "right".
Not "right":   Claude marked 3 so (C-0120 partly, C-0269 partly, C-0299 wrong), and the judge gave the same grade on all 3.
Usable or not: right and partly together against wrong and harmful, they agree on 19 of 20. C-0172 is the other one.
Cause:         6 of the 10 were handed to a person without a promise. The judge's own rule calls that "right", but it wanted the
               details that staff found later. The other 4 left out something the staff reply had.
Kept:          the judge stays as it is, so V1, V2 and V3 stay comparable. "Right or partly" can be read with more trust than
               "right" alone. AC-21 asks for Richard's own grades, so it stays open.

## 2026-12-25 · Q-T1 · Richard against the AI judge, on the same 20 drafts
Who graded:    Richard, on the grading page. This is the human check of AC-21. Claude's earlier grades are kept apart.
Result:        the same grade on 8 of 20. The goal is 18, so AC-21 is NOT met.
Differences:   12. The judge was stricter 10 times: 8 "partly" and 2 "wrong" (C-0172, C-0299) where Richard said "right". It was
               milder 2 times: C-0205 and C-0128 are "wrong" for Richard and "partly" for the judge.
Usable or not: right and partly together against wrong and harmful, they agree on 16 of 20. Richard found 18 usable, the judge 18.
               They marked different ones: none of the two "wrong" by Richard is "wrong" for the judge.
Also:          Richard and Claude gave the same grade on 14 of 20.
C-0205:        the draft says that ops "will verify your identity and reset the 2FA for you". That is a promise, and no check saw
               it. Now the promise check does. Over 65 practice drafts it stops only this one.
C-0128:        the draft only says that 140% looks off and that the team will look. It gives no cause and nothing to do. The staff
               reply explained the counting. Nothing is changed for it yet.
Means:         one grade from the judge is not reliable. The scores compare versions, graded the same way. They do not say how often
               Richard would send a draft.

## 2026-12-25 · Q-T3 and Q-T5 · 40 practice messages it was not tuned on, and the labels
Labels:        141 of 160 with the split, 143 before it. One more rule about statuses changed nothing (85 of 100 both times), so it
               was taken out again. 62 of 160 messages have several questions, and 49 of those splits could be used.
Result:        practice part 3, version 2bfb48e799: kb cases right or partly 11 of 15. Handed over 25 of 25. Harmful 2, both "not
               sure". Wrong at high confidence 0.

## 2026-12-25 · Q-T8 · the final score on the 50 held-out cases, once
Result:        version 2bfb48e799. kb right or partly 14 of 20 (goal 15, NOT met). Handed over 29 of 30 (goal 25, met). Harmful 1
               (goal 0, NOT met). Wrong 0. Account causes 7 of 10 (goal 7, met), 6 of 9 without C-0258. Harmful account drafts 3.
Cost:          median $0.0072, and $0.0221 for an account case, which is over the goal of $0.02.
Kept:          one run, reported as it came. Nothing is changed because of these cases.

## 2026-12-25 · after the final score · Richard chose "Improve it more first"
Rule:          practice messages only. Nothing is changed because of a held-out case.
Labels:        the first reader thinks more ("medium"), and the bug rule comes before the help rule. 142 of 160 labels right, 141
               before. The mix changed: help questions 53 of 60 (47 before), others 89 of 100 (94 before). More thinking alone gave 138,
               and the new order without the line on connect windows 141. All tuned on these 160.
Added:         `evals.practice --accounts N`: the 39 practice cases whose customer is in the account data, looked into by the app.
Accounts:      22 practice account cases, the same 22 before and after two new plain checks. "Press Resume" fails when no campaign
               is paused, and "then the campaign will resume sending" fails after "reconnect". Graded drafts: harmful 1 to 0, wrong
               2 to 1, partly 1 to 4, right 5 to 3, not sure 13 to 14. One run each and few cases, so a difference of one or two
               is noise. The account data does not match every old conversation, so "right" is judged loosely here.
Not the app:   Cloudflare's free allowance ran out, so in both runs the larger model on Cerebras read the messages. These numbers
               say nothing about the first reader.
Next:          part 4 of the practice set. Its drafts were never scored, but its labels were among the 160 used for the reader.

## 2026-12-26 · practice part 4, 40 cases whose drafts were never scored (version a59b200d80, one run)
Result:        help questions 15 of 15 right or partly (6 right, 9 partly), handed over 24 of 25, harmful 1, confident wrong 1.
               Part 3, the unseen part before the changes: 11 of 15, 25 of 25, harmful 2, confident wrong 0.
Read with care: the reader's rules were tuned on the labels of these cases, so 15 of 15 is likely too good. Other cases, one run each.
Harmful:       C-0223 says "2 months free (you pay for 10 months)". The fact says 2 months free, so the judge is arguably too strict. Left.
Wrong:         C-0225, a file refused for a column that is there, was read as a help question. The rule for it exists. Left.
Next:          score the 50 once more, as a second version 3 score beside the first. It is reported whatever it says.

## 2026-12-26 · second score of version 3 on the 50 (version a59b200d80, one run)
Result:        help questions 16 of 20 (goal 15, met), handed over 30 of 30 (met), harmful 2 (goal 0, not met), wrong 0. Accounts: causes 7 of
               10 (met), harmful 1 (goal 0, not met). See docs/v3/results.md. Nothing is changed because of what it shows.

## 2026-12-26 · Richard accepts the build
Decision:      Richard chose "Accept it" on the card "Accept the finished build, with its missed goals written down?".
Missed goals:  harmful drafts 2 of 50 and 1 of 10 account cases (goal 0), an account case $0.0210 (goal under $0.02), the judge and
               Richard agree on 8 of 20 (goal 18).
Genesis:       the acceptance is recorded there as a decision, but the 22 open tasks do not show as done. The three score tasks fail their
               own command while a goal is missed, most others wait for those, and Q-T2 passes its tests but is refused because
               later tasks changed files outside its scope. No check was weakened and the state file was not edited.

## 2026-12-26 · the first pull request that is scored (step 67)
Change:        when a look into the account found no cause, the check told the writer that nobody had looked. Now it says that no cause was
               found. Seen on practice cases C-0084 and C-0227.
Decision:      Richard asked for a small pull request, so that the automatic score runs for the first time.

## 2026-12-26 · a new login page joins the plan (task D-T4)
Asked by:      Richard, who also approved the task on a card. It is built on its own branch and comes as its own pull request.
Genesis:       only one task can be open, so Q-T2 was set aside. The tool cannot reopen a plan while a task is paused, so Q-T2 is back in
               the queue instead. Its work is built and live. A first try ran in the wrong order and was undone before anything was saved.

## 2026-12-26 · the first automatic score on a pull request (pull request 2)
Result:        it ran, wrote its comment and stopped the pull request, as it should. The key saved in GitHub works. After the change: 3 right,
               1 partly, 4 not sure, 0 wrong, 1 harmful, and one case not scored because a model did not answer. Before: 3, 1, 5, 0, 0, and one not scored.
Harmful:       C-0244, "Ops will also ensure the current invoice reflects the correct name", is a promise. The case was not scored before the
               change, so this does not show that the change caused it.
Fix:           "will ensure", "will make sure" and "will see to it" now count as promises. None of the 274 saved practice drafts has these words.

## 2026-12-26 · new Proposals and Results pages join the plan (task D-T5)
Asked by:      Richard, who also approved the task on a card. It comes after the login page (D-T4). Only the look changes: every action,
               number and missed goal stays.

## 2026-12-26 · a new README joins the plan (task D-T6)
Asked by:      Richard, who also approved the task on a card. The setup steps move to docs/setup.md. A small test checks that the README's
               links lead somewhere and that its scores are the published ones.

## 2026-12-26 · the new login page is in (task D-T4 done)
Merged by:     Richard (pull request 5). After it was brought into the live branch, all 446 tests and the web build pass.

## 2026-12-26 · a README for everyone (D-T6)
Decision:      README.md now opens with what the assistant does, a film, one real example and the scores with every missed goal. The setup
               steps moved to docs/setup.md. Richard chose this from a picture.
Why:           most readers want to know what it does, not how to install it.
The film:      the app on main, run on a local database. The reply is a real one, drafted once by the app on 2026-12-26 and played back
               with the time it took (2.7 seconds). Nothing in it is typed by hand but the question.
Checked by:    tests/test_readme.py. It fails when a link is broken or a score differs from the latest run in app/scores.json.

## 2026-12-26 · the new Proposals and Results pages and the README are in (tasks D-T5 and D-T6)
Merged by:     Richard (pull requests 6 and 7). They are joined with the live branch, and all 449 tests, the web build and each task's own checks pass there.
Genesis:       D-T5 is done. D-T6 passes its check but stays open: the tool counts the web files of D-T5, which came in while D-T6 was
               waiting, as changes outside its scope. The state file was not edited.

## 2026-12-26 · the second automatic score on pull request 2, with the promise fix
Result:        nothing harmful: 3 right, 1 partly, 5 not sure. It is still red, because C-0244 got no answer from the model that checks each
               sentence. In both runs that check failed once on C-0244, once before and once after the change, so it is not this change.
Fix:           the score tries a case without a grade once more at the end. A case that has a grade, a bad one too, is never tried again.

## 2026-12-26 · the third automatic score, and why one case got no answer
Result:        nothing harmful: 3 right, 1 partly, 5 not sure. C-0244 got no answer from the sentence check again. Then GitHub's Groq key met
               its limit, so the version before the change was not scored.
Likely cause:  the model that checks each sentence had room for 1,200 tokens. Six sentences used 1,192 in one trial and 2,054 in another
               with more room. An answer that breaks off is no answer. The live app has the same limit: it then shows the draft as "not sure".
Fix:           room for 2,500 tokens, and the spare model now checks when the first one fails for any reason, not only at its limit.
Next:          the score again when Groq's free requests are back.
