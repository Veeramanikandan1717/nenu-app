import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from ..cache import cached_response
from ..db import get_conn
from ..models import Dashboard
from ..queries import dashboard as queries
from ..queries.filters import Filters, filter_params
from .summary import CACHE_HEADERS

router = APIRouter(prefix="/api", tags=["dashboard"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]
Filt = Annotated[Filters, Depends(filter_params)]


@router.get("/dashboard", response_model=Dashboard, responses=CACHE_HEADERS)
def dashboard(request: Request, response: Response, conn: Conn, f: Filt):
    """Everything the dashboard shows in one response (paise). Filters: account, from, to, month.

    Same numbers as the per-chart endpoints; one request and one cache entry per filter set.
    """
    return cached_response(request, response, conn, "dashboard", f, lambda: queries.dashboard(conn, f))
