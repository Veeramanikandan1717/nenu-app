import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from ..cache import cached_response
from ..db import get_conn
from ..models import MonthlySummary
from ..queries import summary
from ..queries.filters import Filters, filter_params

router = APIRouter(prefix="/api/summary", tags=["summary"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]
Filt = Annotated[Filters, Depends(filter_params)]

CACHE_HEADERS = {
    200: {"headers": {"ETag": {"description": "Data version + filters"}, "X-Cache": {"description": "HIT or MISS"}}},
    304: {"description": "Not modified: the client's copy (If-None-Match) is current"},
}


@router.get("/monthly", response_model=MonthlySummary, responses=CACHE_HEADERS)
def monthly(request: Request, response: Response, conn: Conn, f: Filt):
    """Income and expenses per month (paise). Filters: account, from, to, month. Cached by data version."""
    return cached_response(
        request, response, conn, "summary.monthly", f, lambda: {"months": summary.monthly(conn, f)}
    )
