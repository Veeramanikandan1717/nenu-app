import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from ..db import get_conn
from ..importers.pipeline import run_import, run_to_dict
from ..models import ImportRun

router = APIRouter(prefix="/api/imports", tags=["imports"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


@router.post("", response_model=ImportRun)
def reload_files(conn: Conn):
    """Load both files again. Safe to call any number of times."""
    try:
        return run_import(conn)
    except Exception as exc:  # the run row records the error too
        raise HTTPException(status_code=500, detail=f"Import failed: {exc}") from exc


@router.get("", response_model=list[ImportRun])
def list_imports(conn: Conn, limit: Annotated[int, Query(ge=1, le=100)] = 20):
    """Recent loads, newest first: per-file counts, checks, and warnings."""
    rows = conn.execute("SELECT * FROM import_runs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [run_to_dict(r) for r in rows]
