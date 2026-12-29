"""Caching for read endpoints, keyed by a data version.

`data_version` is a number in the database that goes up only when stored data
really changes: a load that inserts or updates rows, or (from M3) a user
category correction. A reload that changes nothing keeps the version, so
caches stay warm.

Two layers, both keyed by the version, so there is nothing to invalidate by
hand and stale numbers cannot be served:

1. In-process LRU cache of query results:  (endpoint, db id + version, filters) -> result
2. HTTP ETag per response: W/"v<version>-<hash of db id + endpoint + filters>".
   Responses carry `Cache-Control: no-cache`, so the browser always asks, and
   gets `304 Not Modified` (no body, no query) while the data is unchanged.

The version is read from SQLite on every request (one primary-key lookup), so
this stays correct with several worker processes: each keeps its own LRU, but
all of them see the same version.
"""

import hashlib
import sqlite3
import threading
from collections import OrderedDict
from collections.abc import Callable, Hashable
from typing import Any

from fastapi import Request, Response

VERSION_KEY = "data_version"


def current_version(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT value FROM app_state WHERE key = ?", (VERSION_KEY,)).fetchone()
    return int(row[0]) if row else 0


def cache_token(conn: sqlite3.Connection) -> str:
    """'<db id>:<data version>' — identifies the data a cached result was computed from."""
    rows = dict(conn.execute("SELECT key, value FROM app_state WHERE key IN ('db_id', ?)", (VERSION_KEY,)).fetchall())
    return f"{rows.get('db_id', '-')}:{rows.get(VERSION_KEY, '0')}"


def bump_version(conn: sqlite3.Connection) -> int:
    """Call inside the same database transaction as the data change."""
    conn.execute(
        """INSERT INTO app_state (key, value) VALUES (?, '1')
           ON CONFLICT(key) DO UPDATE SET value = CAST(value AS INTEGER) + 1""",
        (VERSION_KEY,),
    )
    return current_version(conn)


class VersionedCache:
    """Small thread-safe LRU. Keys include the data version, so old entries simply age out."""

    def __init__(self, maxsize: int = 512):
        self.maxsize = maxsize
        self._data: OrderedDict[Hashable, Any] = OrderedDict()
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def get_or_compute(self, key: Hashable, compute: Callable[[], Any]) -> tuple[Any, bool]:
        """Returns (value, was_hit). Callers must treat the value as read-only."""
        with self._lock:
            if key in self._data:
                self._data.move_to_end(key)
                self.hits += 1
                return self._data[key], True
            self.misses += 1
        value = compute()  # outside the lock; two concurrent misses just compute twice
        with self._lock:
            self._data[key] = value
            self._data.move_to_end(key)
            while len(self._data) > self.maxsize:
                self._data.popitem(last=False)
        return value, False

    def clear(self) -> None:
        with self._lock:
            self._data.clear()
            self.hits = self.misses = 0

    def stats(self) -> dict[str, int]:
        with self._lock:
            return {"entries": len(self._data), "max_entries": self.maxsize, "hits": self.hits, "misses": self.misses}


cache = VersionedCache()


def _etag(name: str, token: str, params: Hashable) -> str:
    db_id, version = token.split(":")
    digest = hashlib.sha1(f"{db_id}|{name}|{params!r}".encode()).hexdigest()[:16]
    return f'W/"v{version}-{digest}"'


def _matches(if_none_match: str | None, etag: str) -> bool:
    if not if_none_match:
        return False
    tags = [t.strip() for t in if_none_match.split(",")]
    return "*" in tags or etag in tags


def cached_response(
    request: Request,
    response: Response,
    conn: sqlite3.Connection,
    name: str,
    params: Hashable,
    compute: Callable[[], Any],
) -> Any:
    """Serve a GET endpoint through both cache layers.

    Returns a 304 Response when the client already has this version, otherwise
    the (possibly cached) result with ETag / Cache-Control / X-Cache headers set.
    """
    token = cache_token(conn)
    etag = _etag(name, token, params)
    headers = {"ETag": etag, "Cache-Control": "no-cache"}

    if _matches(request.headers.get("if-none-match"), etag):
        return Response(status_code=304, headers=headers)

    value, hit = cache.get_or_compute((name, token, params), compute)
    response.headers.update(headers)
    response.headers["X-Cache"] = "HIT" if hit else "MISS"
    return value
