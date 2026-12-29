"""Caching must speed up repeat reads and never serve stale numbers."""

import shutil

import pytest
from fastapi.testclient import TestClient

from app import db
from app.cache import VersionedCache, current_version
from app.config import Settings
from app.importers.pipeline import run_import
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_repeat_request_is_served_from_cache(client):
    params = {"from": "2026-01", "to": "2026-03", "account": "bank"}
    first = client.get("/api/summary/monthly", params=params)
    second = client.get("/api/summary/monthly", params=params)
    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"
    assert first.json() == second.json()
    assert first.headers["ETag"] == second.headers["ETag"]


def test_different_filters_get_different_entries(client):
    a = client.get("/api/summary/monthly", params={"month": "2026-04"})
    b = client.get("/api/summary/monthly", params={"month": "2026-05"})
    assert a.headers["ETag"] != b.headers["ETag"]
    assert a.json() != b.json()


def test_etag_gives_304_when_unchanged(client):
    first = client.get("/api/summary/monthly")
    again = client.get("/api/summary/monthly", headers={"If-None-Match": first.headers["ETag"]})
    assert again.status_code == 304
    assert again.content == b""
    assert again.headers["ETag"] == first.headers["ETag"]


def test_reload_without_changes_keeps_the_cache(client):
    before = client.get("/api/summary/monthly")
    version = client.get("/api/meta").json()["data_version"]
    run = client.post("/api/imports").json()
    assert run["stats"]["data_version"] == version  # nothing changed -> same version
    after = client.get("/api/summary/monthly", headers={"If-None-Match": before.headers["ETag"]})
    assert after.status_code == 304


def test_meta_reports_cache_stats(client):
    body = client.get("/api/meta").json()
    assert body["data_version"] >= 1
    assert body["cache"]["hits"] >= 1 and body["cache"]["entries"] >= 1


def test_changed_data_moves_the_version(tmp_path, data_dir):
    """Edit a copy of the bank file: the reload updates a row and bumps the version."""
    work = tmp_path / "data"
    work.mkdir()
    for f in data_dir.iterdir():
        shutil.copy(f, work / f.name)
    settings = Settings(data_dir=work, db_path=tmp_path / "t.db", static_dir=tmp_path)

    with db.connection(settings.db_path) as conn:
        db.init_db(conn)
        run_import(conn, settings)
        v1 = current_version(conn)

        run_import(conn, settings)
        assert current_version(conn) == v1  # unchanged reload

        csv = work / "bank-account.csv"
        csv.write_bytes(csv.read_bytes().replace(b"POS 459100XXXXXX1234 DAILY BASKET", b"POS 459100XXXXXX1234 DAILY BASKET 2", 1))
        run = run_import(conn, settings)
        assert run["stats"]["updated"] == 1
        assert current_version(conn) == v1 + 1


def test_lru_evicts_oldest():
    c = VersionedCache(maxsize=2)
    c.get_or_compute("a", lambda: 1)
    c.get_or_compute("b", lambda: 2)
    c.get_or_compute("a", lambda: 1)  # a is now most recent
    c.get_or_compute("c", lambda: 3)  # evicts b
    assert c.get_or_compute("a", lambda: "recomputed") == (1, True)
    assert c.get_or_compute("b", lambda: "recomputed") == ("recomputed", False)


def test_two_databases_never_share_cache_entries(tmp_path, data_dir):
    """A recreated database restarts its version at 1; its db id keeps caches apart."""
    from app.cache import cache_token

    tokens = []
    for name in ("a.db", "b.db"):
        settings = Settings(data_dir=data_dir, db_path=tmp_path / name, static_dir=tmp_path)
        with db.connection(settings.db_path) as conn:
            db.init_db(conn)
            run_import(conn, settings)
            tokens.append(cache_token(conn))
    assert tokens[0].split(":")[1] == tokens[1].split(":")[1] == "1"  # same version number
    assert tokens[0] != tokens[1]  # different databases
