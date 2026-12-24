"""Finds the customer's workspace and has it investigated, through a login that can only read."""

import os
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from app import bug_report, trace
from app.investigate import investigate

CHECKED = ("account", "bug")  # who must act, from the understand step, when the account may show the cause


@contextmanager
def connect():
    url = os.environ.get("ACCOUNTS_READONLY_URL")
    if not url:
        raise psycopg.OperationalError("ACCOUNTS_READONLY_URL is not set")
    with psycopg.connect(url, connect_timeout=5, row_factory=dict_row) as conn:
        conn.read_only = True  # the login cannot write either
        yield conn


def workspaces(conn: psycopg.Connection, email: str) -> list[dict]:
    """The workspaces of exactly this email. Never of a similar one."""
    with trace.step("find workspaces", "tool") as span:
        rows = conn.execute(
            "SELECT w.id, w.name, s.plan FROM users u JOIN memberships m ON m.user_id = u.id"
            " JOIN workspaces w ON w.id = m.workspace_id LEFT JOIN subscriptions s ON s.workspace_id = w.id"
            " WHERE u.email = %s ORDER BY w.name, w.id",
            (email.strip().lower(),),
        ).fetchall()
        span.update(output=[row["id"] for row in rows])
    return rows


def why_not(gated: dict, needs: str | None, email: str) -> str | None:
    """Why the account is not looked at, before any of its data is touched. None means that it may be."""
    if not gated["allow"]:
        return "refused"
    if needs is None:
        return "unclear"
    if needs not in CHECKED:
        return "not needed"
    return None if email.strip() else "no email"


def check(gated: dict, needs: str | None, email: str, picked: str | None, message: str) -> dict:
    """{"status": ...}, with the workspace and what was found in it when that is "found", or the workspaces to choose
    from when it is "choose"."""
    status = why_not(gated, needs, email)
    if status:
        return {"status": status}
    try:
        with connect() as conn:
            rows = workspaces(conn, email)
            chosen = rows if len(rows) == 1 else [row for row in rows if row["id"] == picked]
            if chosen:
                found = investigate(conn, chosen[0]["id"], message)
                found["errors"] = bug_report.problems(conn, chosen[0]["id"], found)
                return {"status": "found", "workspace": chosen[0], "investigation": found}
    except psycopg.Error as error:
        trace.log.error("account data unavailable: %s", type(error).__name__)
        return {"status": "unavailable"}
    return {"status": "choose", "workspaces": rows} if rows else {"status": "unknown email"}
