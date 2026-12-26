# How version 2 could fail (step 63)

Approved by Richard on 2026-12-26.

| Situation | What goes wrong | Can it be shown? |
|---|---|---|
| **A. A month of feedback, and the trial length changes** | Meera's "outdated" ratings are saved, but nobody acts on them. The new trial length goes into the fact sheet, while the old help pages still say 7 days. The assistant then reads two different answers. | Yes. With the trial changed to 10 days in a test copy, 2 stored help texts still said 7 days. Version 3's search for contradictions found neither. |
| **B. "I changed the prompt and it feels better"** | A change can fix one thing and quietly break another. | Yes. One change to version 1 sorted more messages correctly (17 of 30, up from 11). But help questions answered fell from 17 to 9 of 20, and drafts that were sure but wrong or harmful rose from 4 to 7. |
| **C. The 10% that are bugs** | The assistant can't fix them, because Larkline's code isn't here. A suggested fix could not be tested. The customer still waits days for Rohan. | Partly. 30 of 300 messages are bugs. The waiting time was not measured. |
| **D. "Can it just reply in Slack by itself?"** | One confident wrong answer in public, and people stop trusting it. | Yes. Version 2 was sure about 17 of 50 drafts, and 4 of those were wrong or harmful. That is about 1 in 4. |
| **E. My own: promises in new words** | The assistant is stopped when it promises something in words we know, like "we will refund you". The same promise in other words gets through. | Yes. In a test of 6 made-up promises, version 3's check missed 4, such as "Ops will take care of the refund for you". |

**The one I'd fix first is E,** because a broken promise costs money and trust, and the draft looks fine.

Where the numbers come from: B from `docs/v1/results.md`, D from `evals/results/heldout-036adca87c.jsonl`. A and E were run on version 3's code on
2026-12-26, with `contradictions.find` and `checks.PROMISES`; the six promises were made up for the test.
