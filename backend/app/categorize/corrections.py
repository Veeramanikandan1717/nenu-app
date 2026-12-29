"""User category corrections.

A correction is stored in `category_overrides`, never in `transactions`, so
reloading the files cannot overwrite it. Every change is also written to
`category_changes`. Each change is one database transaction that also moves
the data version, so cached dashboard numbers are refreshed at once.
"""

import sqlite3
from datetime import datetime, timezone

from ..cache import bump_version
from .categories import BY_NAME


class NotFound(LookupError):
    pass


class Invalid(ValueError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _current(conn: sqlite3.Connection, txn_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT id, amount, auto_category, category, user_changed FROM v_transactions WHERE id = ?", (txn_id,)
    ).fetchone()
    if row is None:
        raise NotFound(txn_id)
    return row


def set_category(conn: sqlite3.Connection, txn_id: str, category: str) -> bool:
    """Save the user's category. Returns False if nothing changed.

    Choosing the automatic category again removes the correction (same as reset).
    """
    cat = BY_NAME.get(category)
    if cat is None:
        raise Invalid(f"Unknown category {category!r}")

    conn.execute("BEGIN IMMEDIATE")
    try:
        row = _current(conn, txn_id)
        if cat.money_in_only and row["amount"] < 0:
            raise Invalid(f"'{category}' is for money coming in; this transaction is money going out")
        if row["category"] == category:
            conn.execute("ROLLBACK")
            return False

        now = _now()
        if category == row["auto_category"]:
            conn.execute("DELETE FROM category_overrides WHERE transaction_id = ?", (txn_id,))
            action = "reset"
        else:
            conn.execute(
                """INSERT INTO category_overrides (transaction_id, category, updated_at) VALUES (?, ?, ?)
                   ON CONFLICT(transaction_id) DO UPDATE SET category = excluded.category, updated_at = excluded.updated_at""",
                (txn_id, category, now),
            )
            action = "set"
        conn.execute(
            """INSERT INTO category_changes (transaction_id, action, old_category, new_category, changed_at)
               VALUES (?, ?, ?, ?, ?)""",
            (txn_id, action, row["category"], category, now),
        )
        bump_version(conn)
        conn.execute("COMMIT")
        return True
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise


def reset_category(conn: sqlite3.Connection, txn_id: str) -> bool:
    """Go back to the automatic category. Returns False if there was no correction."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        row = _current(conn, txn_id)
        if not row["user_changed"]:
            conn.execute("ROLLBACK")
            return False
        now = _now()
        conn.execute("DELETE FROM category_overrides WHERE transaction_id = ?", (txn_id,))
        conn.execute(
            """INSERT INTO category_changes (transaction_id, action, old_category, new_category, changed_at)
               VALUES (?, 'reset', ?, ?, ?)""",
            (txn_id, row["category"], row["auto_category"], now),
        )
        bump_version(conn)
        conn.execute("COMMIT")
        return True
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
