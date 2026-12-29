import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response

from ..cache import cached_response
from ..categorize import corrections
from ..categorize.categories import BY_NAME
from ..db import get_conn
from ..models import CategoryInfo, CategoryUpdate, TransactionDetail, TransactionPage
from ..queries import transactions as queries
from ..queries.filters import Filters, filter_params
from .summary import CACHE_HEADERS

router = APIRouter(prefix="/api", tags=["transactions"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]
Filt = Annotated[Filters, Depends(filter_params)]


@router.get("/categories", response_model=list[CategoryInfo], responses=CACHE_HEADERS)
def list_categories(request: Request, response: Response, conn: Conn):
    """The category list, in display order, with how each one counts and how many rows use it."""
    return cached_response(request, response, conn, "categories", (), lambda: queries.categories(conn))


@router.get("/transactions", response_model=TransactionPage, responses=CACHE_HEADERS)
def list_transactions(
    request: Request,
    response: Response,
    conn: Conn,
    filters: Filt,
    category: Annotated[str | None, Query(max_length=64, description="Exact category name")] = None,
    kind: Annotated[
        Literal["income", "expense", "transfer", "investment", "excluded"] | None,
        Query(description="How the row counts (follows the category)"),
    ] = None,
    direction: Annotated[Literal["in", "out"] | None, Query(description="Money in or money out")] = None,
    quality: Annotated[
        Literal["ok", "fixed", "needs_review", "issues"] | None,
        Query(description="'issues' = fixed or needs review"),
    ] = None,
    changed: Annotated[bool | None, Query(description="Only rows the user corrected (true) or not (false)")] = None,
    q: Annotated[str | None, Query(max_length=100, description="Search description, merchant, category, or exact reference")] = None,
    sort: Annotated[Literal[tuple(queries.SORTS)], Query()] = "date",  # type: ignore[valid-type]
    order: Annotated[Literal["asc", "desc"], Query()] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
):
    """The filtered, sorted, paged transaction list.

    Same period and account filters as the dashboard, so a click-through shows
    exactly the rows behind a number. Sorting happens on the server, over all
    matching rows, with the id as a tie-breaker so pages never overlap.
    """
    if category is not None and category not in BY_NAME:
        raise HTTPException(status_code=422, detail=f"Unknown category {category!r}")
    lq = queries.ListQuery(
        filters=filters, category=category, kind=kind, direction=direction, quality=quality,
        changed=changed, q=(q or "").strip() or None, sort=sort, order=order, page=page, page_size=page_size,
    )  # fmt: skip
    return cached_response(request, response, conn, "transactions", lq, lambda: queries.list_transactions(conn, lq))


@router.get("/transactions/{txn_id}", response_model=TransactionDetail)
def get_transaction(txn_id: str, conn: Conn):
    """One transaction with its source values, notes, and category history."""
    txn = queries.get_one(conn, txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail=f"No transaction {txn_id}")
    return txn


@router.patch("/transactions/{txn_id}", response_model=TransactionDetail)
def update_category(txn_id: str, body: CategoryUpdate, conn: Conn):
    """Correct the category. The correction survives every reload.

    Choosing the automatic category again removes the correction.
    """
    try:
        corrections.set_category(conn, txn_id, body.category)
    except corrections.NotFound:
        raise HTTPException(status_code=404, detail=f"No transaction {txn_id}") from None
    except corrections.Invalid as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    return queries.get_one(conn, txn_id)


@router.delete("/transactions/{txn_id}/category", response_model=TransactionDetail)
def reset_category(txn_id: str, conn: Conn):
    """Remove the user's correction and go back to the automatic category."""
    try:
        corrections.reset_category(conn, txn_id)
    except corrections.NotFound:
        raise HTTPException(status_code=404, detail=f"No transaction {txn_id}") from None
    return queries.get_one(conn, txn_id)
