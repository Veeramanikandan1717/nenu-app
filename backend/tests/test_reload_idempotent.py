"""Loading the files a second time must not change any number."""

from app import db
from app.config import Settings
from app.importers.pipeline import run_import
from app.queries import summary
from app.queries.filters import Filters


def snapshot(conn):
    rows = conn.execute("SELECT id, txn_date, amount, kind FROM transactions ORDER BY id").fetchall()
    return [tuple(r) for r in rows], summary.monthly(conn, Filters())


def test_loading_twice_changes_nothing(tmp_path, data_dir):
    settings = Settings(data_dir=data_dir, db_path=tmp_path / "t.db", static_dir=tmp_path)
    with db.connection(settings.db_path) as conn:
        db.init_db(conn)

        first = run_import(conn, settings)
        before = snapshot(conn)
        second = run_import(conn, settings)
        after = snapshot(conn)

    assert first["stats"]["inserted"] == 804  # 484 bank + 320 card
    assert second["stats"]["inserted"] == 0
    assert second["stats"]["updated"] == 0
    assert second["stats"]["unchanged"] == 804
    assert second["file_hashes"] == first["file_hashes"]
    assert before == after


def test_concurrent_loads_do_not_duplicate(tmp_path, data_dir):
    """Two loads at once, each with its own connection: one waits for the other (BEGIN IMMEDIATE)."""
    import threading

    import app.importers.pipeline as pipeline

    settings = Settings(data_dir=data_dir, db_path=tmp_path / "c.db", static_dir=tmp_path)
    with db.connection(settings.db_path) as conn:
        db.init_db(conn)

    # Bypass the in-process lock so only the database lock protects us (as with two worker processes).
    real_lock = pipeline._import_lock
    pipeline._import_lock = _NoLock()
    errors, runs = [], []

    def load():
        try:
            with db.connection(settings.db_path) as c:
                runs.append(run_import(c, settings))
        except Exception as exc:  # pragma: no cover - reported below
            errors.append(exc)

    try:
        threads = [threading.Thread(target=load) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        pipeline._import_lock = real_lock

    assert errors == []
    with db.connection(settings.db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 804
    assert sorted(r["stats"]["inserted"] for r in runs) == [0, 804]


class _NoLock:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False
