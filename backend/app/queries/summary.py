"""Aggregations for the dashboard."""

import sqlite3

from .filters import Filters


def month_range(first: str, last: str) -> list[str]:
    """'2025-11', '2026-02' -> ['2025-11', '2025-12', '2026-01', '2026-02']."""
    y, m = map(int, first.split("-"))
    end_y, end_m = map(int, last.split("-"))
    months = []
    while (y, m) <= (end_y, end_m):
        months.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return months


def data_bounds(conn: sqlite3.Connection) -> tuple[str | None, str | None]:
    row = conn.execute("SELECT MIN(month), MAX(month) FROM transactions").fetchone()
    return row[0], row[1]


def monthly(conn: sqlite3.Connection, f: Filters) -> list[dict]:
    """Income and expenses per month, in paise.

    income   = money in on 'income' rows
    expenses = money out on 'expense' rows, minus refunds on 'expense' rows
    Transfers, investments and failed payments are not counted.
    Every month in the range is returned, even if it has no rows, so the chart
    axis does not jump when a filter is applied.
    """
    where, params = f.where()
    rows = conn.execute(
        f"""SELECT month,
                   COALESCE(SUM(CASE WHEN kind = 'income'  THEN amount END), 0)  AS income,
                   -COALESCE(SUM(CASE WHEN kind = 'expense' THEN amount END), 0) AS expenses
            FROM v_transactions
            {where}
            GROUP BY month""",
        params,
    ).fetchall()
    by_month = {r["month"]: (r["income"], r["expenses"]) for r in rows}

    lo, hi = data_bounds(conn)
    first = f.month_from or lo
    last = f.month_to or hi
    if not first or not last:
        return []

    out = []
    for month in month_range(first, last):
        income, expenses = by_month.get(month, (0, 0))
        out.append({"month": month, "income": income, "expenses": expenses, "net": income - expenses})
    return out
