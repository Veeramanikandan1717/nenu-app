import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends

from ..cache import cache, current_version
from ..db import get_conn
from ..importers.pipeline import run_to_dict
from ..models import Meta

router = APIRouter(prefix="/api", tags=["meta"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/meta", response_model=Meta)
def meta(conn: Conn):
    """What data exists: accounts, month range, row count, last load."""
    accounts = [r[0] for r in conn.execute("SELECT DISTINCT account FROM transactions ORDER BY account")]
    first, last, count = conn.execute("SELECT MIN(month), MAX(month), COUNT(*) FROM transactions").fetchone()
    run = conn.execute("SELECT * FROM import_runs ORDER BY id DESC LIMIT 1").fetchone()
    details = [dict(r) for r in conn.execute("SELECT id, name, type, last4 FROM accounts ORDER BY id")]
    return {
        "accounts": accounts,
        "account_details": [d for d in details if d["id"] in accounts],
        "first_month": first,
        "last_month": last,
        "transaction_count": count,
        "data_version": current_version(conn),
        "last_import": run_to_dict(run) if run else None,
        "cache": cache.stats(),
    }
