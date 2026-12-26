"""A report that Rohan can act on, written by code from what was read (FR-45). It names a log line for each claim, and
says what is unknown. No model writes it, so it cannot invent a line. It proposes no patch."""

import psycopg

SAME = """
SELECT count(DISTINCT workspace_id) FROM logs
WHERE service = %(service)s AND msg = %(msg)s AND level = %(level)s
  AND line->>'error' IS NOT DISTINCT FROM %(error)s AND line->>'reason' IS NOT DISTINCT FROM %(reason)s"""
FIRST = """
SELECT id, ts FROM logs
WHERE workspace_id = %(workspace)s AND service = %(service)s AND msg = %(msg)s AND level = %(level)s
  AND line->>'error' IS NOT DISTINCT FROM %(error)s AND line->>'reason' IS NOT DISTINCT FROM %(reason)s
ORDER BY ts, id LIMIT 1"""


def problems(conn: psycopg.Connection, workspace: str, investigation: dict) -> list[dict]:
    """Each warning or error a finding rests on, since when this customer has it, and how many workspaces have the same.
    Only that number leaves the other workspaces."""
    cited = [s for f in investigation["findings"] if not f["problems"] for s in f["evidence"] if s.startswith("logs:")]
    found = []
    for source in dict.fromkeys(cited):
        line = investigation["evidence"][source]
        if line.get("level") not in ("warn", "error"):
            continue
        same = {key: line.get(key) for key in ("service", "msg", "level", "error", "reason")}
        first = conn.execute(FIRST, {**same, "workspace": workspace}).fetchone()
        found.append(
            {
                "source": source,
                "line": line,
                "first": f"logs:{first['id']}",
                "since": first["ts"].isoformat(),
                "workspaces": conn.execute(SAME, same).fetchone()["count"],
            }
        )
    return found


def write(message: str, account: dict) -> str | None:
    """The report as text to paste. None when the account was not read."""
    looked = account.get("investigation")
    if not looked:
        return None
    lines = ["What the customer sees", message.strip(), "", f"Workspace: {account['workspace']['id']}", f"Data up to: {looked['now']}"]
    findings = [f for f in looked["findings"] if not f["problems"]]
    if findings:
        lines += ["", "What was found"]
        lines += [f"- {f['text']} ({', '.join(f['evidence'])})" for f in findings]
    lines += ["", "In the logs"]
    for p in looked.get("errors", []):
        line = p["line"]
        what = ", ".join(str(line[key]) for key in ("msg", "error", "reason") if line.get(key))
        lines.append(f"- {line['service']} {line['level']}: {what} ({p['source']})")
        lines.append(f"  First seen here {p['since']} ({p['first']}). Workspaces with the same line: {p['workspaces']}.")
    if not looked.get("errors"):
        lines.append("- No warning or error line was found for this.")
    lines += ["", "Not known", f"- {looked['unknown'] or 'Why it happens. Nobody has read the code for this.'}"]
    if looked["stopped"]:
        lines.append("- The look was cut short, so more may be wrong.")
    return "\n".join(lines)
