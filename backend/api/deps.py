from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from engine.database import DB_PATH


@contextmanager
def readonly_conn() -> Iterator[sqlite3.Connection]:
    """Yields a read-only SQLite connection (URI ?mode=ro) and always closes it."""
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
