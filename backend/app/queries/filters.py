"""The one place where request filters become SQL.

Every summary and list endpoint uses the same filters, so the dashboard and
the transaction list always agree. Values always go in as SQL parameters.
More filters (category, kind, search) are added in later milestones.
"""

from dataclasses import dataclass
from typing import Annotated, Literal

from fastapi import HTTPException, Query

MONTH = r"^\d{4}-(0[1-9]|1[0-2])$"


@dataclass(frozen=True)
class Filters:
    account: str | None = None
    month_from: str | None = None
    month_to: str | None = None

    def where(self, *extra: str) -> tuple[str, list]:
        """SQL WHERE for these filters, plus any fixed extra clauses (no user input in `extra`)."""
        clauses: list[str] = list(extra)
        params: list = []
        if self.account:
            clauses.append("account = ?")
            params.append(self.account)
        if self.month_from:
            clauses.append("month >= ?")
            params.append(self.month_from)
        if self.month_to:
            clauses.append("month <= ?")
            params.append(self.month_to)
        sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        return sql, params


def filter_params(
    account: Annotated[Literal["bank", "card"] | None, Query(description="Leave out for all accounts")] = None,
    month_from: Annotated[str | None, Query(alias="from", pattern=MONTH, description="First month, YYYY-MM")] = None,
    month_to: Annotated[str | None, Query(alias="to", pattern=MONTH, description="Last month, YYYY-MM")] = None,
    month: Annotated[str | None, Query(pattern=MONTH, description="Single month, YYYY-MM (sets from and to)")] = None,
) -> Filters:
    if month:
        month_from = month_to = month
    if month_from and month_to and month_from > month_to:
        raise HTTPException(status_code=422, detail="'from' must not be after 'to'")
    return Filters(account=account, month_from=month_from, month_to=month_to)
