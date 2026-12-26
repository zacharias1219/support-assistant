# V1 dry run, 2026-12-23

The V1 pipeline run by hand on two practice messages, never the held-out 50. Throwaway script, not committed.
Search ran in memory because there is no database yet, and nothing was sent to Langfuse. Meaning search used
bge-small-en-v1.5; keyword search used a small BM25 library, so Tiger's ranking may differ a little.
108 of the 116 cards were searched; the 8 marked stale were left out. 81 confirmed facts were in the prompt.

| Stage | C-0085, a price question | C-0244, a wrong charge and an old company name |
|---|---|---|
| Understand, gpt-oss-20b | 0.7 s, 141 in, 50 out, 2 queries | 0.7 s, 161 in, 130 out, 3 queries |
| Search, 8 cards | 0.02 s | 0.03 s |
| Write, gpt-oss-120b | 1.4 s, 2,911 in, 727 out | 0.9 s, 2,844 in, 354 out |
| Checks | failed: $1,170 is in no fact | all pass |
| Retry | 1.1 s, 2,931 in, 576 out. Failed: one quote out of 16 is not in its source | not needed |
| Result | "checks failed", "not sure" | label ops, "not sure", no refund promised |

## Where reality differed from the plan
1. **Check 4 caught a real mistake.** The model worked out an annual price of $1,170. Ten months at $129 is
   $1,290. So the writer must never calculate an amount.
2. **Too many citations sink a good draft.** The retry had 16 citations; one was wrong, so the whole draft was
   marked failed. The spec now caps citations at 8.
3. **The reply claimed knowledge it did not have.** For C-0244 it said "I see that you were on the Growth plan
   at the $99 rate", but V1 cannot see accounts. No check catches this. The writer is now told to say only what
   the customer said, and the eval judge must look for it.
4. **The minute limit is tight.** One draft with a retry left 864 of 8,000 tokens for that minute, so about one
   retried draft, or two clean ones, per minute.
5. **It is quicker than budgeted**: 2 to 4 seconds of model time, against a limit of 10.
6. The embedding model did not download with the default settings here; HF_HUB_DISABLE_XET=1 fixed it.

Two messages show that the pieces fit together. They do not measure quality; the 50 do that.
