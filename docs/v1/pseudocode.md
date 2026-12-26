# V1 pseudocode

```
PREPARE (by hand)   ingest set + docs -> cards -> mask -> held-out check -> embed -> store
PER MESSAGE         passcode -> history -> understand -> search -> write -> checks -> mask -> trace -> save -> show
                                                                     ^        |
                                                                     +- once -+
FEEDBACK            thumbs + reason + sent text -> store -> attach to trace
```

## Prepare
| Stage | In -> out | If it fails |
|---|---|---|
| Read | kb/cards.jsonl -> cards not marked stale | stop |
| Mask | text -> text with [email], [phone] | stop |
| Held-out check | card ids and links against docs/v0/heldout-ids.txt -> overlap count, printed | any overlap: stop, store nothing |
| Embed | text -> 384 numbers | stop |
| Store | cards -> database, replaced in one transaction | roll back, old cards stay |

## Per message
Times and tokens are from docs/v1/dry-run.md; those marked * are guesses.

| Stage | In -> out | Time | Tokens in / out | If it fails |
|---|---|---|---|---|
| Passcode | code -> session | 0 s* | 0 | "Wrong passcode" |
| History | conversation id -> earlier messages | 0.1 s* | 0 | say so, continue without it |
| Understand | message + history -> 1 to 3 queries | 0.7 s | 160 / 130 | search with the raw message |
| Search | queries -> keyword list + meaning list -> merged top 8 | 0.5 s* | 0 | keep the message, "knowledge base unavailable", no draft |
| Write | 8 cards + confirmed facts + conversation -> reply, note, label, confidence, citations | 1 to 2 s | 2,900 / 350 to 730 | keep the message, "drafting unavailable", no draft |
| Checks | draft -> pass, or the list of failures | 0 s | 0 | retry write once with the failures, then "checks failed" and "not sure" |
| Mask, trace | stages, time, tokens, cost, card ids -> Langfuse | in the background | 0 | log the failure; the draft is still shown |
| Save, show | draft -> database, screen | 0.1 s* | 0 | show the draft and say it was not saved |

Merge: each card scores 1 / (60 + rank) in every list it appears in, added up.

## Checks, plain code only
1. Every citation id is a card retrieved for this draft or a confirmed fact.
2. Every quote appears word for word in its source.
3. No promise words.
4. Every dollar amount is in a confirmed fact, and in a fact this reply cites. The old-customer $99 fact may be
   cited only when the customer says they subscribed before 2026-09-01.
5. At least one citation, unless confidence is "not sure".
