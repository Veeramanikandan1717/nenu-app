"""Parse the credit card JSON export.

- amount_minor is paise. The entry `type` decides the direction, not the sign:
    charge, fee -> money out (expense)
    refund      -> money back (lowers spending)
    payment     -> paying the card bill (transfer, not counted)
  A sign that disagrees with the type is corrected and flagged for review.
- posted_at carries an offset (+05:30); the reporting date is the date in
  Indian time, so a 23:30 purchase stays in its month.
- Repeated ids are duplicates and dropped (exact copy) or dropped with a
  warning (different content).
- Every entry must have id, posted_at (with offset), merchant, amount_minor
  and a known type; otherwise it is skipped with a warning.
"""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .merchants import canonical
from .records import ParseResult, Txn

IST = timezone(timedelta(hours=5, minutes=30))  # India has no daylight saving

KINDS = {"charge": "expense", "fee": "expense", "refund": "expense", "payment": "transfer"}
MONEY_OUT = {"charge", "fee"}


def _problem(entry: Any) -> str | None:
    """Why an entry cannot be imported, or None."""
    if not isinstance(entry, dict):
        return "entry is not an object"
    if not isinstance(entry.get("id"), str) or not entry["id"].strip():
        return "missing id"
    if not isinstance(entry.get("merchant"), str) or not entry["merchant"].strip():
        return "missing merchant"
    amount = entry.get("amount_minor")
    if not isinstance(amount, int) or isinstance(amount, bool):
        return f"amount_minor is not a whole number: {amount!r}"
    if entry.get("type") not in KINDS:
        return f"unsupported type {entry.get('type')!r}"
    try:
        posted = datetime.fromisoformat(str(entry.get("posted_at")))
    except ValueError:
        return f"posted_at is not a timestamp: {entry.get('posted_at')!r}"
    if posted.tzinfo is None:
        return f"posted_at has no time zone: {entry.get('posted_at')!r}"
    label = entry.get("label")
    if label is not None and not isinstance(label, str):
        return f"label is not text: {label!r}"
    return None


def parse_card_json(path: Path) -> ParseResult:
    data = path.read_bytes()
    result = ParseResult(source="card", file_name=path.name, file_sha256=hashlib.sha256(data).hexdigest())
    doc = json.loads(data)
    if not isinstance(doc, dict) or not isinstance(doc.get("transactions"), list):
        raise ValueError("Card JSON has no 'transactions' list")

    card = doc.get("card") or {}
    result.checks["card"] = {k: card.get(k) for k in ("name", "last4", "currency")}
    result.checks["exported_at"] = doc.get("exported_at")
    if card.get("currency") not in (None, "INR"):
        raise ValueError(f"Unsupported card currency {card.get('currency')!r}")

    seen: dict[str, tuple[dict, int]] = {}
    sums = {t: 0 for t in KINDS}

    for position, entry in enumerate(doc["transactions"], start=1):
        result.rows_read += 1
        problem = _problem(entry)
        if problem:
            result.skipped += 1
            result.warn(position, f"{problem}; entry skipped")
            continue

        txn_id = entry["id"]
        if txn_id in seen:
            first, first_pos = seen[txn_id]
            result.duplicates += 1
            if first == entry:
                result.warn(position, f"exact duplicate of entry {first_pos} (id {txn_id}); dropped")
            else:
                result.warn(position, f"id {txn_id} already used by entry {first_pos} with different content; dropped")
            continue
        seen[txn_id] = (entry, position)

        card_type = entry["type"]
        minor = entry["amount_minor"]
        amount = -abs(minor) if card_type in MONEY_OUT else abs(minor)  # our convention: + in, - out
        posted = datetime.fromisoformat(entry["posted_at"])
        sums[card_type] += abs(minor)

        txn = Txn(
            id=f"card:{txn_id}",
            account="card",
            txn_date=posted.astimezone(IST).date(),
            description=entry["merchant"],
            amount=amount,
            kind=KINDS[card_type],
            raw=entry,
            line=position,
            source_type="card_json",
            source_kind=card_type,
            merchant=canonical(entry["merchant"]),
            posted_at=entry["posted_at"],
            original_label=entry.get("label"),
        )
        if (minor > 0) != (card_type in MONEY_OUT) and minor != 0:
            txn.flag("needs_review", f"{card_type} with amount_minor {minor}: sign disagrees with type; type used")
            result.warn(position, txn.notes[-1])
        result.txns.append(txn)

    result.checks["sum_by_type"] = sums
    return result
