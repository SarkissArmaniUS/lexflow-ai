"""LangGraph checkpoints in PostgreSQL. A paused review keeps its state in the database,
so it can be resumed after an API restart.

The schema comes from infrastructure/db/02-checkpoints.sql. This module never runs
PostgresSaver.setup(): the API role has no rights to change the schema.
"""
import psycopg
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg.rows import dict_row

from app.config import DATABASE_URL

_saver: PostgresSaver | None = None
_conn: psycopg.Connection | None = None


def get_checkpointer() -> PostgresSaver:
    global _saver, _conn
    if _saver is None:
        # PostgresSaver needs autocommit and prepare_threshold=0 (see the library docs).
        _conn = psycopg.connect(DATABASE_URL, autocommit=True, prepare_threshold=0, row_factory=dict_row)
        _saver = PostgresSaver(_conn)
    return _saver


def reset_checkpointer() -> None:
    """Closes the connection. The next call opens a new one. Used by tests to simulate a restart."""
    global _saver, _conn
    if _conn is not None:
        _conn.close()
    _saver = None
    _conn = None
