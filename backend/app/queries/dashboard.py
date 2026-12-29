"""Everything the dashboard screen shows, in one query set (served by GET /api/dashboard).

Counting rules (same everywhere):
  income      = money in on 'income' rows (salary, bonus, interest)
  expenses    = money out on 'expense' rows minus money back on 'expense' rows
                (refunds, friends paying back their share)
  invested    = money out on 'investment' rows (SIP); not an expense
  transfers   = card bill payments and own-account transfers; never counted
  excluded    = failed payments and their reversals; never counted

`kind` here is the effective one from v_transactions: it follows the category,
so a user correction (e.g. to "Transfer") moves the row in or out of the totals.
"""

import sqlite3

from .filters import Filters
from .summary import data_bounds, month_range, monthly

TOP_MERCHANTS = 5


def _totals(conn: sqlite3.Connection, f: Filters) -> dict:
    where, params = f.where()
    r = conn.execute(
        f"""SELECT
                COALESCE(SUM(CASE WHEN kind = 'income' THEN amount END), 0)                    AS income,
                -COALESCE(SUM(CASE WHEN kind = 'expense' THEN amount END), 0)                  AS expenses,
                -COALESCE(SUM(CASE WHEN kind = 'expense' AND amount < 0 THEN amount END), 0)   AS expenses_gross,
                COALESCE(SUM(CASE WHEN kind = 'expense' AND amount > 0 THEN amount END), 0)    AS refunds,
                -COALESCE(SUM(CASE WHEN kind = 'investment' THEN amount END), 0)               AS invested,
                COUNT(*)                                                                       AS transaction_count
            FROM v_transactions {where}""",
        params,
    ).fetchone()
    out = dict(r)
    out["net"] = out["income"] - out["expenses"]
    return out


def _previous_period(conn: sqlite3.Connection, f: Filters, first: str, last: str) -> dict | None:
    """Same-length period just before [first, last], for 'vs previous period'. None if no data there."""
    months = month_range(first, last)
    y, m = map(int, first.split("-"))
    shifted = []
    for _ in range(len(months)):
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
        shifted.append(f"{y:04d}-{m:02d}")
    prev_first, prev_last = shifted[-1], shifted[0]
    lo, _ = data_bounds(conn)
    if lo is None or lo > prev_last:
        return None
    totals = _totals(conn, Filters(account=f.account, month_from=prev_first, month_to=prev_last))
    return {
        "from": prev_first,
        "to": prev_last,
        "complete": lo <= prev_first,  # False if the data starts inside that period
        "income": totals["income"],
        "expenses": totals["expenses"],
        "net": totals["net"],
    }


def _accounts(conn: sqlite3.Connection, f: Filters) -> list[dict]:
    where, params = f.where("kind = 'expense'")
    spent = {
        r["account"]: (r["expenses"], r["n"])
        for r in conn.execute(
            f"SELECT account, -SUM(amount) AS expenses, COUNT(*) AS n FROM v_transactions {where} GROUP BY account",
            params,
        )
    }
    rows = conn.execute("SELECT id, name, type, last4 FROM accounts ORDER BY id").fetchall()
    return [
        {
            "account": r["id"],
            "name": r["name"],
            "type": r["type"],
            "last4": r["last4"],
            "expenses": spent.get(r["id"], (0, 0))[0],
            "expense_count": spent.get(r["id"], (0, 0))[1],
        }
        for r in rows
        if f.account in (None, r["id"])
    ]


def _top_merchants(conn: sqlite3.Connection, f: Filters) -> list[dict]:
    where, params = f.where("kind = 'expense'")
    rows = conn.execute(
        f"""SELECT merchant, COUNT(*) AS count, -SUM(amount) AS expenses
            FROM v_transactions {where}
            GROUP BY merchant
            ORDER BY expenses DESC, merchant
            LIMIT {TOP_MERCHANTS}""",
        params,
    ).fetchall()
    return [dict(r) for r in rows]


def _categories(conn: sqlite3.Connection, f: Filters) -> list[dict]:
    """Expenses by category, largest first. Sums to totals.expenses (tested)."""
    where, params = f.where("kind = 'expense'")
    rows = conn.execute(
        f"""SELECT category, -SUM(amount) AS expenses, COUNT(*) AS count
            FROM v_transactions {where}
            GROUP BY category
            ORDER BY expenses DESC, category""",
        params,
    ).fetchall()
    return [dict(r) for r in rows]


def _not_counted(conn: sqlite3.Connection, f: Filters) -> dict:
    """Money that moved but is not income or expense, so the user can see why."""
    where, params = f.where()
    r = conn.execute(
        f"""SELECT
                -COALESCE(SUM(CASE WHEN kind = 'transfer' AND source_kind = 'BILLPAY' THEN amount END), 0)        AS bank_bill_payments,
                COALESCE(SUM(CASE WHEN kind = 'transfer' AND source_kind = 'payment' THEN amount END), 0)         AS card_payments_received,
                -COALESCE(SUM(CASE WHEN kind = 'transfer' AND source_kind = 'TRF' AND amount < 0 THEN amount END), 0) AS own_transfers_out,
                COALESCE(SUM(CASE WHEN kind = 'transfer' AND source_kind = 'TRF' AND amount > 0 THEN amount END), 0)  AS own_transfers_in,
                -COALESCE(SUM(CASE WHEN kind = 'investment' THEN amount END), 0)                AS investments,
                COALESCE(SUM(CASE WHEN kind = 'excluded' AND amount < 0 THEN 1 END), 0)         AS failed_payments,
                -COALESCE(SUM(CASE WHEN kind = 'excluded' AND amount < 0 THEN amount END), 0)   AS failed_amount
            FROM v_transactions {where}""",
        params,
    ).fetchone()
    out = dict(r)
    # The same bill payment appears in both files; show it once (bank side unless only the card is selected).
    out["card_bill_payments"] = out["card_payments_received"] if f.account == "card" else out["bank_bill_payments"]
    return out


def dashboard(conn: sqlite3.Connection, f: Filters) -> dict:
    lo, hi = data_bounds(conn)
    first, last = f.month_from or lo, f.month_to or hi
    if not first or not last:
        return {"period": None, "totals": _totals(conn, f), "previous": None, "monthly": [],
                "accounts": [], "categories": [], "top_merchants": [], "not_counted": _not_counted(conn, f)}  # fmt: skip
    return {
        "period": {"from": first, "to": last, "months": len(month_range(first, last))},
        "totals": _totals(conn, f),
        "previous": _previous_period(conn, f, first, last),
        "monthly": monthly(conn, f),
        "accounts": _accounts(conn, f),
        "categories": _categories(conn, f),
        "top_merchants": _top_merchants(conn, f),
        "not_counted": _not_counted(conn, f),
    }
