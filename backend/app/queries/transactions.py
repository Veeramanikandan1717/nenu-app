"""Reading transactions: one row, the category list, and the filtered, sorted, paged list."""

import json
import math
import sqlite3
from dataclasses import dataclass
from typing import Any

from .filters import Filters

# Sort keys the API accepts, mapped to fixed SQL. User input never reaches the SQL text.
SORTS: dict[str, str] = {
    "date": "txn_date",
    "amount": "amount",
    "description": "description COLLATE NOCASE",
    "merchant": "COALESCE(merchant, description) COLLATE NOCASE",
    "category": "category COLLATE NOCASE",
    "account": "account",
}


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    account, reference = row["id"].split(":", 1)
    return {
        "id": row["id"],
        "account": row["account"],
        "date": row["txn_date"],
        "month": row["month"],
        "description": row["description"],
        "merchant": row["merchant"],
        "reference": reference,
        "amount": row["amount"],
        "kind": row["kind"],
        "category": row["category"],
        "category_group": row["category_group"],
        "auto_category": row["auto_category"],
        "auto_kind": row["auto_kind"],
        "category_source": row["category_source"],
        "user_changed": bool(row["user_changed"]),
        "user_changed_at": row["user_changed_at"],
        "quality": row["quality"],
        "notes": json.loads(row["notes"]) if row["notes"] else [],
        "source_type": row["source_type"],
        "source_kind": row["source_kind"],
        "value_date": row["value_date"],
        "posted_at": row["posted_at"],
        "original_label": row["original_label"],
        "linked_id": row["linked_id"],
    }


def get_one(conn: sqlite3.Connection, txn_id: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM v_transactions WHERE id = ?", (txn_id,)).fetchone()
    if row is None:
        return None
    out = row_to_dict(row)
    out["raw"] = json.loads(row["raw"])
    out["history"] = [
        dict(r)
        for r in conn.execute(
            """SELECT action, old_category, new_category, changed_at
               FROM category_changes WHERE transaction_id = ? ORDER BY id""",
            (txn_id,),
        )
    ]
    return out


def categories(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """SELECT c.name, c.grp, c.kind, c.money_in_only, COUNT(v.id) AS count
           FROM categories c LEFT JOIN v_transactions v ON v.category = c.name
           GROUP BY c.name ORDER BY c.sort_order"""
    ).fetchall()
    return [
        {"name": r["name"], "group": r["grp"], "kind": r["kind"], "money_in_only": bool(r["money_in_only"]),
         "count": r["count"]}  # fmt: skip
        for r in rows
    ]


@dataclass(frozen=True)
class ListQuery:
    """Everything that decides which rows the list shows and in what order."""

    filters: Filters
    category: str | None = None
    kind: str | None = None  # effective kind: income / expense / transfer / investment / excluded
    direction: str | None = None  # in / out
    quality: str | None = None  # ok / fixed / needs_review / issues (= fixed or needs_review)
    changed: bool | None = None  # only rows the user corrected (True) or did not (False)
    q: str | None = None
    sort: str = "date"
    order: str = "desc"
    page: int = 1
    page_size: int = 50

    def where(self) -> tuple[str, list]:
        extra: list[str] = []
        params: list = []
        if self.category:
            extra.append("category = ?")
            params.append(self.category)
        if self.kind:
            extra.append("kind = ?")
            params.append(self.kind)
        if self.direction == "in":
            extra.append("amount > 0")
        elif self.direction == "out":
            extra.append("amount < 0")
        if self.quality == "issues":
            extra.append("quality <> 'ok'")
        elif self.quality:
            extra.append("quality = ?")
            params.append(self.quality)
        if self.changed is not None:
            extra.append("user_changed = ?")
            params.append(1 if self.changed else 0)
        if self.q:
            like = "%" + self.q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            extra.append(
                "(description LIKE ? ESCAPE '\\' OR merchant LIKE ? ESCAPE '\\'"
                " OR category LIKE ? ESCAPE '\\' OR substr(id, instr(id, ':') + 1) = ?)"
            )
            params += [like, like, like, self.q]
        # Extra clauses come first in Filters.where, so their parameters go first too.
        sql, base_params = self.filters.where(*extra)
        return sql, params + base_params


def list_transactions(conn: sqlite3.Connection, lq: ListQuery) -> dict[str, Any]:
    where, params = lq.where()
    totals = conn.execute(
        f"""SELECT COUNT(*) AS n,
                   COALESCE(SUM(CASE WHEN amount > 0 THEN amount END), 0) AS money_in,
                   COALESCE(SUM(CASE WHEN amount < 0 THEN -amount END), 0) AS money_out
            FROM v_transactions {where}""",
        params,
    ).fetchone()
    total = totals["n"]
    pages = max(1, math.ceil(total / lq.page_size))
    direction = "ASC" if lq.order == "asc" else "DESC"
    # The id tie-breaker keeps the order stable, so no row shows on two pages or none.
    order_by = f"{SORTS[lq.sort]} {direction}, id {direction}"
    rows = conn.execute(
        f"SELECT * FROM v_transactions {where} ORDER BY {order_by} LIMIT ? OFFSET ?",
        [*params, lq.page_size, (lq.page - 1) * lq.page_size],
    ).fetchall()
    return {
        "items": [row_to_dict(r) for r in rows],
        "total": total,
        "page": lq.page,
        "page_size": lq.page_size,
        "pages": pages,
        "money_in": totals["money_in"],
        "money_out": totals["money_out"],
        "sort": lq.sort,
        "order": lq.order,
    }
