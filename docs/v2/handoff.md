# Handoff: V2

For the session that lists new breaks and picks one candidate for V3. Close V2 only when the open rows of
`docs/v2/results.md` are filled.

- **Live:** the same address as V1. Account checks start there once `ACCOUNTS_READONLY_URL` is set in Railway. Until
  then the screen says "Account not checked: data unavailable".
- **What is new:** the gate, finding the customer by exact email, the investigation with its limits, findings with raw
  records, the sixth check, and the new desk.
- **Breaks:** `docs/v2/break-report.md`; breaks 3 and 4 are not run on the live app yet.
- **Gate:** 20 of 20 on gpt-oss-safeguard-20b, about $0.00006 and 0.3 seconds each.
- **What the investigation used:** in the real runs so far the overview named the cause, and no lookup was needed. The
  10 cases will show whether the 8 lookups earn their place.
- **Weak spots:** a finding must cite a record that was read, but nothing checks that the record says it. The two
  models that carry the gate and the investigation are marked "preview" by Groq and can change.
- **Trap to remember:** `senders.status` is stale since 2026-10-01 and is never read; the newest sender-worker line is.
