import os

import psycopg
from pgvector.psycopg import register_vector
from psycopg_pool import ConnectionPool

_pool: ConnectionPool | None = None


def _url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise psycopg.OperationalError("DATABASE_URL is not set")
    return url


def create_extension() -> None:
    with psycopg.connect(_url(), connect_timeout=10) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")


def connect() -> psycopg.Connection:
    """One connection for a script. What it changes is kept when its with block ends."""
    conn = psycopg.connect(_url(), connect_timeout=10)  # Neon sleeps when idle and needs a moment to wake
    register_vector(conn)
    return conn


def connection():
    """An open connection for the app, because opening one takes about ten trips to the store. It is checked first, since
    Neon drops connections when it falls asleep. Every statement is kept at once."""
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            _url(), min_size=0, max_size=4, timeout=10, open=True, check=ConnectionPool.check_connection,
            configure=register_vector, kwargs={"autocommit": True, "connect_timeout": 10},
        )  # fmt: skip
    return _pool.connection()


def close() -> None:
    global _pool
    if _pool:
        _pool.close()
    _pool = None
