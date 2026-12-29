"""SQLite connection helpers and schema migrations. Plain sqlite3, no ORM.

Connections run in autocommit mode; code that writes several rows opens its
own transaction explicitly (`BEGIN IMMEDIATE`), so it is always clear where a
unit of work starts and ends.

Migrations are numbered SQL files in app/migrations. The database records the
last one applied in `PRAGMA user_version`; each file runs once, in its own
transaction.
"""

import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .config import settings

MIGRATIONS_DIR = Path(__file__).with_name("migrations")
BUSY_TIMEOUT_SECONDS = 10


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = Path(db_path or settings.db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(
        path,
        timeout=BUSY_TIMEOUT_SECONDS,  # wait for another writer instead of failing at once
        isolation_level=None,  # autocommit; transactions are explicit
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def migrations() -> list[tuple[int, Path]]:
    found = []
    for path in MIGRATIONS_DIR.glob("*.sql"):
        m = re.match(r"^(\d+)_", path.name)
        if m:
            found.append((int(m.group(1)), path))
    return sorted(found)


def init_db(conn: sqlite3.Connection) -> int:
    """Apply any migrations the database has not seen yet. Returns the schema version."""
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    for number, path in migrations():
        if number <= current:
            continue
        try:
            conn.executescript(f"BEGIN IMMEDIATE;\n{path.read_text()}\nPRAGMA user_version = {number};\nCOMMIT;")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        current = number
    _sync_reference_data(conn)
    return current


def _sync_reference_data(conn: sqlite3.Connection) -> None:
    """Tables whose rows are defined in code (the category list)."""
    if current_version_has_categories(conn):
        from .categorize.categories import sync_categories

        conn.execute("BEGIN IMMEDIATE")
        try:
            sync_categories(conn)
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise


def current_version_has_categories(conn: sqlite3.Connection) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'categories'").fetchone() is not None


@contextmanager
def connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


def get_conn() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: one connection per request."""
    with connection() as conn:
        yield conn
