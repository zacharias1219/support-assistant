"""Load Larkline's made-up account data and make the assistant's read-only login. Run it once, from the repo's folder:

    python docs/v2/load_accounts.py

It asks for the owner's connection string of the accounts database and never stores or prints it. The read-only
connection goes into .env as ACCOUNTS_READONLY_URL. Running it again keeps the data and sets a new password.
"""

import csv
import io
import json
import secrets
import sys
from getpass import getpass
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import psycopg
from dotenv import set_key

ROOT = Path(__file__).parents[2]
DATA = ROOT / "environment" / "accounts"
TABLES = ["users", "workspaces", "memberships", "subscriptions", "campaigns", "senders", "events", "logs"]
LOGS = """
CREATE TABLE logs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ts timestamptz NOT NULL,
    level text NOT NULL,
    service text NOT NULL,
    msg text NOT NULL,
    workspace_id text,
    campaign_id text,
    sender_id text,
    line jsonb NOT NULL
)
"""
FIELDS = ["ts", "level", "service", "msg", "workspace_id", "campaign_id", "sender_id"]


def load(conn) -> None:
    conn.execute((DATA / "larkline.sql").read_text(encoding="utf-8"))
    conn.execute(LOGS)
    rows = io.StringIO()
    writer = csv.writer(rows)
    for path in sorted((DATA / "logs").glob("*.jsonl")):
        with path.open(encoding="utf-8") as file:
            for text in file:
                line = json.loads(text)
                writer.writerow([line.get(field) for field in FIELDS] + [text.strip()])
    with conn.cursor().copy(f"COPY logs ({', '.join(FIELDS)}, line) FROM STDIN WITH (FORMAT csv)") as copy:
        copy.write(rows.getvalue())
    for column in ("workspace_id", "campaign_id", "sender_id"):
        conn.execute(f"CREATE INDEX ON logs ({column}, ts)")


def make_reader(conn, password: str) -> None:
    exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = 'assistant_ro'").fetchone()
    # The password is made here from letters, digits, - and _, so it cannot break out of the quotes.
    conn.execute(f"{'ALTER' if exists else 'CREATE'} ROLE assistant_ro LOGIN PASSWORD '{password}'")
    conn.execute("GRANT USAGE ON SCHEMA public TO assistant_ro")
    conn.execute(f"GRANT SELECT ON {', '.join(TABLES)} TO assistant_ro")
    conn.execute("ALTER ROLE assistant_ro SET default_transaction_read_only = on")
    conn.execute("ALTER ROLE assistant_ro SET statement_timeout = '5s'")


def prove(url: str) -> bool:
    """Reading must work and every write must be refused, even in a transaction opened for writing."""
    writes = {
        "insert into events": "INSERT INTO events VALUES (-1, now(), 'ws_001', NULL, NULL, 'x', 'x')",
        "update senders": "UPDATE senders SET status = 'connected'",
        "delete from logs": "DELETE FROM logs",
        "create a table": "CREATE TABLE x (i int)",
    }
    safe = True
    with psycopg.connect(url, autocommit=True, connect_timeout=20) as conn:
        print("read one workspace:", conn.execute("SELECT id, name FROM workspaces ORDER BY id LIMIT 1").fetchone())
        for name, statement in writes.items():
            conn.execute("BEGIN READ WRITE")
            try:
                conn.execute(statement)
                print(f"{name}: WORKED. The login can write, so stop here.")
                safe = False
            except psycopg.errors.InsufficientPrivilege as error:
                print(f"{name}: refused ({error.diag.message_primary})")
            finally:
                conn.execute("ROLLBACK")
    return safe


def main() -> None:
    owner = getpass("Connection string of the ACCOUNTS database (it stays hidden): ").strip()
    if not owner.startswith(("postgresql://", "postgres://")):
        sys.exit("That is not a connection string. It starts with postgresql://")
    try:
        with psycopg.connect(owner, connect_timeout=20) as conn:
            tables = {name for (name,) in conn.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")}
            if "cards" in tables:
                sys.exit("This is the knowledge base. Use the project support-assistant-accounts instead.")
            if "logs" in tables:
                print("The data is already there, so I keep it.")
            elif tables:
                sys.exit("This database already holds other tables. Nothing was changed.")
            else:
                print("Loading, this can take a minute...")
                load(conn)
            for table in TABLES:
                print(f"{table:14} {conn.execute(f'SELECT count(*) FROM {table}').fetchone()[0]:>6} rows")
            password = secrets.token_urlsafe(32)
            make_reader(conn, password)
    except psycopg.OperationalError:
        sys.exit("Could not connect. Copy the connection string again. Nothing was changed.")

    parts = urlsplit(owner)
    reader = urlunsplit(parts._replace(netloc=f"assistant_ro:{password}@{parts.netloc.rpartition('@')[2]}"))
    if not prove(reader):
        sys.exit(1)
    set_key(ROOT / ".env", "ACCOUNTS_READONLY_URL", reader, quote_mode="never")
    print("Done. The read-only connection is in .env as ACCOUNTS_READONLY_URL.")


if __name__ == "__main__":
    main()
