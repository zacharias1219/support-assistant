import os

import psycopg
from pgvector.psycopg import register_vector


def _open() -> psycopg.Connection:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise psycopg.OperationalError("DATABASE_URL is not set")
    return psycopg.connect(url, connect_timeout=5)


def create_extensions() -> None:
    with _open() as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute("CREATE EXTENSION IF NOT EXISTS pg_textsearch")


def connect() -> psycopg.Connection:
    conn = _open()
    register_vector(conn)
    return conn
