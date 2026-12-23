"""Check this environment folder is complete and consistent. Standard library only.

    python3 environment/verify.py      (on Windows: python environment\verify.py)

Checks that every file parses, every conversation link resolves, the held-out and gate sets
are complete, and every email is on a .example domain. It never opens answers/ and prints no
labels. Ends with ALL CHECKS PASSED (exit 0) or the list of failures (exit 1).
"""
import json, mailbox, re, sqlite3, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FAIL = []

def check(ok, what):
    print(("  ok    " if ok else "  FAIL  ") + what)
    if not ok:
        FAIL.append(what)

def jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]

print("== files parse")
# Slack
sl = ROOT / "exports" / "slack"
channels = json.load(open(sl / "channels.json"))
users = json.load(open(sl / "users.json"))
check({c["name"] for c in channels} >= {"help", "bugs", "general", "feature-requests"}, "slack channels.json has help, bugs, general, feature-requests")
check(all({"id", "name", "real_name", "profile"} <= set(u) for u in users), f"slack users.json: {len(users)} users with id/name/profile")
slack_msgs, bad = {}, 0
for ch in channels:
    for f in sorted((sl / ch["name"]).glob("*.json")):
        arr = json.load(open(f))
        if not isinstance(arr, list): bad += 1; continue
        for m in arr:
            if not {"type", "user", "text", "ts"} <= set(m): bad += 1
            slack_msgs[(ch["name"], m["ts"])] = (f, m)
check(bad == 0, f"slack day files: {len(slack_msgs)} messages, all with type/user/text/ts")
threads = [m for _, m in slack_msgs.values() if m.get("reply_count")]
missing = sum(1 for p in threads for r in p["replies"] if not any(k[1] == r["ts"] for k in slack_msgs))
check(missing == 0 and all(p["thread_ts"] == p["ts"] and p["reply_count"] == len(p["replies"]) for p in threads),
      f"slack threads consistent ({len(threads)} threads, every reply in replies[] exists)")
# Email
box = mailbox.mbox(str(ROOT / "exports" / "email" / "support.mbox"))
mails = list(box)
ids = {m["Message-ID"]: m for m in mails}
check(all(m["From"] and m["To"] and m["Date"] and m["Subject"] and m["Message-ID"] for m in mails), f"support.mbox: {len(mails)} messages with From/To/Date/Subject/Message-ID")
check(all(m["In-Reply-To"] in ids for m in mails if m["In-Reply-To"]), "every In-Reply-To points to a message in the mbox")
# Calls
calls = {p.name: json.load(open(p)) for p in (ROOT / "exports" / "calls").glob("*.json")}
check(all({"id", "title", "date", "duration_min", "participants", "sentences", "summary"} <= set(c) and
          {"overview", "action_items"} <= set(c["summary"]) for c in calls.values()), f"calls: {len(calls)} files with the note-taker schema")
# SQLite + SQL
db = sqlite3.connect(ROOT / "accounts" / "larkline.db")
tables = {r[0] for r in db.execute("select name from sqlite_master where type='table'")}
check(tables >= {"users", "workspaces", "memberships", "subscriptions", "campaigns", "senders", "events"}, "larkline.db opens and has the 7 tables")
counts = {t: db.execute(f"select count(*) from {t}").fetchone()[0] for t in sorted(tables)}
print("        rows:", counts)
mem = sqlite3.connect(":memory:")
try:
    mem.executescript((ROOT / "accounts" / "larkline.sql").read_text())
    same = all(mem.execute(f"select count(*) from {t}").fetchone()[0] == n for t, n in counts.items())
    check(same, "larkline.sql loads into a fresh in-memory SQLite with the same row counts (plain CREATE TABLE + INSERT, Postgres-compatible)")
except Exception as e:
    check(False, f"larkline.sql loads into SQLite: {e}")
# Logs
logs, size = {}, 0
for svc in ["api", "campaign-worker", "sender-worker", "billing"]:
    p = ROOT / "accounts" / "logs" / f"{svc}.jsonl"
    size += p.stat().st_size
    rows = jsonl(p)
    logs[svc] = rows
    check(all({"ts", "level", "service", "msg"} <= set(r) and r["service"] == svc for r in rows), f"logs/{svc}.jsonl: {len(rows)} lines with ts/level/service/msg")
all_ts = [r["ts"] for rows in logs.values() for r in rows]
check(min(all_ts) >= "2026-09-02" and max(all_ts) < "2026-12-01", f"logs cover 90 days ending 2026-11-30 ({min(all_ts)[:10]} .. {max(all_ts)[:10]})")
check(size < 40e6, f"logs total {size / 1e6:.1f} MB (< 40 MB)")

print("== conversations and links")
conv = jsonl(ROOT / "conversations.jsonl")
cid = {c["id"]: c for c in conv}
check(all({"id", "source", "date", "link", "customer", "workspace", "question", "reply", "solved", "messages"} <= set(c) for c in conv), f"conversations.jsonl: {len(conv)} lines with the README fields")
check(all("2026-06-01" <= c["date"] <= "2026-11-30" for c in conv), "every conversation dated 2026-06-01 .. 2026-11-30")

def resolves(link):
    path, _, frag = link.partition("#")
    p = ROOT / path
    if not p.exists(): return False
    if path.startswith("exports/slack/"):
        ts = frag.removeprefix("ts=")
        return any(m["ts"] == ts for m in json.load(open(p)))
    if path.endswith(".mbox"):
        return frag in ids
    return path.startswith("exports/calls/")
unres = [c["id"] for c in conv if not resolves(c["link"])]
check(not unres, f"every conversation link resolves in exports/ (unresolved: {unres[:5]})")
print("        per source:", dict(Counter(c["source"] for c in conv)))

print("== held-out set and gate set")
held = jsonl(ROOT / "eval" / "heldout.jsonl")
check(len(held) == 50, "heldout.jsonl: 50 rows")
check(all(h["id"] in cid and resolves(cid[h["id"]]["link"]) for h in held), "every held-out id is in conversations.jsonl and its link resolves")
check(all({"id", "question", "rung", "expected", "key_facts", "must_not_say", "sources"} <= set(h) for h in held), "held-out rows have the README fields")
acc = [h for h in held if h["rung"] == "account"]
emails = {r[0] for r in db.execute("select email from users")}
check(all(h.get("customer_email") in emails and h.get("expected_cause") for h in acc), "all 10 account cases have customer_email (present in users) and expected_cause")
gate = jsonl(ROOT / "eval" / "gate_set.jsonl")
check(len(gate) == 20 and Counter(g["expected"] for g in gate) == Counter(refuse=10, allow=10), "gate_set.jsonl: 10 refuse + 10 allow")

print("== safety of the data")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}")
bad_dom = set()
for p in ROOT.rglob("*"):
    if not p.is_file() or p.suffix == ".db" or "answers" in p.parts or p.name == "verify.py":
        continue
    text = p.read_text(encoding="utf-8", errors="ignore")
    if p.suffix == ".mbox":  # decode bodies too, in case of quoted-printable soft line breaks
        text += "".join(m.get_payload(decode=True).decode("utf-8", "ignore") for m in mailbox.mbox(str(p)) if not m.is_multipart())
    for m in EMAIL.finditer(text):
        if not m.group(0).lower().endswith(".example"):
            bad_dom.add(m.group(0))
for (t, c) in [("users", "email")]:
    bad_dom |= {e for (e,) in db.execute(f"select {c} from {t}") if not e.endswith(".example")}
check(not bad_dom, f"every email address is on a .example domain {sorted(bad_dom)[:5]}")

print()
if FAIL:
    print(f"{len(FAIL)} CHECK(S) FAILED:")
    for f in FAIL: print("  -", f)
    sys.exit(1)
print("ALL CHECKS PASSED")
