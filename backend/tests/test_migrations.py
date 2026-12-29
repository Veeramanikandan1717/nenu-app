"""A database made by an older version upgrades in place and keeps its data."""

from app import db


def test_fresh_database_gets_latest_version(tmp_path):
    with db.connection(tmp_path / "new.db") as conn:
        assert db.init_db(conn) == db.migrations()[-1][0]
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(transactions)")}
        assert {"quality", "merchant", "posted_at", "value_date", "linked_id"} <= cols


def test_m1_database_is_upgraded(tmp_path):
    path = tmp_path / "old.db"
    first = db.migrations()[0][1]
    with db.connection(path) as conn:  # build the M1 schema the way M1 did (user_version stayed 0)
        conn.executescript(first.read_text())
        conn.execute("INSERT INTO import_runs (started_at, status) VALUES ('2026-12-28', 'ok')")
        conn.execute(
            """INSERT INTO transactions (id, account, txn_date, month, description, amount, kind, raw, first_run_id, last_run_id)
               VALUES ('bank:1', 'bank', '2026-01-01', '2026-01', 'X', -100, 'expense', '{}', 1, 1)"""
        )
    with db.connection(path) as conn:
        version = db.init_db(conn)
        assert version == db.migrations()[-1][0]
        row = conn.execute("SELECT amount, quality FROM transactions WHERE id = 'bank:1'").fetchone()
        assert tuple(row) == (-100, "ok")
        assert db.init_db(conn) == version  # running again does nothing
