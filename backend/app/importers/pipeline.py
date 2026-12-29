"""Load the files into SQLite.

Loading is idempotent: each transaction has a stable id ('bank:<Ref No>',
'card:<id>'), rows are inserted or updated by that id, and the whole load
runs in one `BEGIN IMMEDIATE` transaction (so a second load, even from
another process, waits instead of interleaving). Loading the same files
twice changes no number and does not move the data version.
"""

import json
import re
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any

from ..cache import bump_version, current_version
from ..categorize.rules import CARD_LABELS, categorize
from ..config import Settings, settings as default_settings
from .bank_csv import parse_bank_csv
from .card_json import parse_card_json
from .merchants import squash
from .records import ParseResult, Txn

_import_lock = threading.Lock()

REVERSAL = re.compile(r"^REV-UPI/[^/]*/(?P<merchant>[^/]+)/PAYMENT FAILED", re.IGNORECASE)
PAIR_WINDOW_DAYS = 3

COLUMNS = (
    "account", "txn_date", "month", "description", "amount", "kind", "raw", "notes",
    "source_type", "source_kind", "value_date", "posted_at", "merchant", "original_label",
    "quality", "linked_id", "auto_category", "category_source",
)  # fmt: skip


# --- rules that look at more than one line --------------------------------------


def pair_failed_payments(result: ParseResult) -> None:
    """Mark a failed bank payment and its reversal as 'excluded'.

    The reversal ('REV-UPI/<ref>/FUEL STATION 21/PAYMENT FAILED') carries a
    different reference than the payment, so we match on: same amount, same
    merchant, payment on or up to 3 days before the reversal, earlier in the file.
    """
    used: set[str] = set()
    for i, rev in enumerate(result.txns):
        m = REVERSAL.match(rev.description)
        if not m or rev.amount <= 0:
            continue
        merchant = squash(m.group("merchant"))
        match: Txn | None = None
        for candidate in reversed(result.txns[:i]):
            if (
                candidate.id not in used
                and candidate.amount == -rev.amount
                and candidate.kind == "expense"
                and merchant in squash(candidate.description)
                and 0 <= (rev.txn_date - candidate.txn_date).days <= PAIR_WINDOW_DAYS
            ):
                match = candidate
                break
        if match is None:
            # No payment to cancel: treat the money as a refund so totals still balance.
            rev.kind = "expense"
            rev.flag("needs_review", "reversal without a matching failed payment; treated as a refund")
            result.warn(rev.line, rev.notes[-1])
            continue
        used.add(match.id)
        match.kind = rev.kind = "excluded"
        match.linked_id, rev.linked_id = rev.id, match.id
        match.notes.append(f"failed payment, reversed by {rev.id}")
        rev.notes.append(f"reversal of failed payment {match.id}")


def match_card_payments(bank: ParseResult, card: ParseResult) -> None:
    """Link each card bill payment in the bank file to the payment the card received.

    Both sides are transfers (never income or expense). Matching proves the
    two files agree and lets the UI show the other side. Same amount, at most
    3 days apart; an unmatched side is flagged for review.
    """
    bills = [t for t in bank.txns if t.source_kind == "BILLPAY"]
    payments = [t for t in card.txns if t.source_kind == "payment"]
    free = list(payments)
    for bill in bills:
        match = next(
            (
                p
                for p in free
                if p.amount == -bill.amount and abs((p.txn_date - bill.txn_date).days) <= PAIR_WINDOW_DAYS
            ),
            None,
        )
        if match is None:
            bill.flag("needs_review", "card bill payment with no matching payment in the card file")
            bank.warn(bill.line, bill.notes[-1])
            continue
        free.remove(match)
        bill.linked_id, match.linked_id = match.id, bill.id
        bill.notes.append(f"card bill payment, received on the card as {match.id}")
        match.notes.append(f"card bill paid from the bank account ({bill.id})")
    for p in free:
        p.flag("needs_review", "card payment with no matching bill payment in the bank file")
        card.warn(p.line, p.notes[-1])

    card.checks["bill_payments"] = {
        "bank_total": -sum(t.amount for t in bills),
        "card_total": sum(t.amount for t in payments),
        "matched": len(payments) - len(free),
        "unmatched_bank": sum(1 for t in bills if t.linked_id is None),
        "unmatched_card": len(free),
    }


def assign_categories(result: ParseResult) -> None:
    """Automatic category for every row; also count where our rule and the card label disagree."""
    disagree: dict[str, int] = {}
    for txn in result.txns:
        txn.auto_category, txn.category_source = categorize(txn)
        if txn.quality == "needs_review" and txn.category_source == "default":
            result.warn(txn.line, txn.notes[-1])
        label = CARD_LABELS.get(txn.original_label or "")
        if label and txn.kind == "expense" and label != txn.auto_category:
            key = f"{txn.merchant}: label {txn.original_label} -> ours {txn.auto_category}"
            disagree[key] = disagree.get(key, 0) + 1
    counts: dict[str, int] = {}
    for txn in result.txns:
        counts[txn.auto_category] = counts.get(txn.auto_category, 0) + 1
    result.checks["categories"] = dict(sorted(counts.items()))
    if disagree:
        result.checks["label_disagreements"] = disagree


# --- storing ---------------------------------------------------------------------


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _values(txn: Txn) -> dict[str, Any]:
    return {
        "account": txn.account,
        "txn_date": txn.txn_date.isoformat(),
        "month": txn.month,
        "description": txn.description,
        "amount": txn.amount,
        "kind": txn.kind,
        "raw": json.dumps(txn.raw, ensure_ascii=False, sort_keys=True),
        "notes": json.dumps(txn.notes, ensure_ascii=False) if txn.notes else None,
        "source_type": txn.source_type,
        "source_kind": txn.source_kind,
        "value_date": txn.value_date.isoformat() if txn.value_date else None,
        "posted_at": txn.posted_at,
        "merchant": txn.merchant,
        "original_label": txn.original_label,
        "quality": txn.quality,
        "linked_id": txn.linked_id,
        "auto_category": txn.auto_category,
        "category_source": txn.category_source,
    }


def _upsert(conn: sqlite3.Connection, txn: Txn, run_id: int) -> str:
    """Insert or update one row. Returns 'inserted', 'updated' or 'unchanged'."""
    values = _values(txn)
    existing = conn.execute(f"SELECT {', '.join(COLUMNS)} FROM transactions WHERE id = ?", (txn.id,)).fetchone()

    if existing is None:
        cols = ", ".join(COLUMNS)
        marks = ", ".join(f":{c}" for c in COLUMNS)
        conn.execute(
            f"INSERT INTO transactions (id, {cols}, first_run_id, last_run_id) VALUES (:id, {marks}, :run, :run)",
            {**values, "id": txn.id, "run": run_id},
        )
        return "inserted"

    if dict(existing) == values:
        conn.execute("UPDATE transactions SET last_run_id = ? WHERE id = ?", (run_id, txn.id))
        return "unchanged"

    sets = ", ".join(f"{c} = :{c}" for c in COLUMNS)
    conn.execute(
        f"UPDATE transactions SET {sets}, last_run_id = :run WHERE id = :id",
        {**values, "id": txn.id, "run": run_id},
    )
    return "updated"


def _update_card_account(conn: sqlite3.Connection, card: ParseResult) -> None:
    meta = card.checks.get("card") or {}
    last4 = meta.get("last4")
    conn.execute(
        "UPDATE accounts SET name = ?, institution = ?, last4 = ?, currency = COALESCE(?, currency) WHERE id = 'card'",
        (
            f"Credit card ••{last4}" if last4 else "Credit card",
            meta.get("name"),
            last4,
            meta.get("currency"),
        ),
    )


def run_import(conn: sqlite3.Connection, settings: Settings = default_settings) -> dict[str, Any]:
    """Parse both files and store them. Returns the import run as a dict."""
    with _import_lock:
        run_id = conn.execute(
            "INSERT INTO import_runs (started_at, status) VALUES (?, 'running')", (_now(),)
        ).lastrowid

        try:
            bank = parse_bank_csv(settings.bank_file)
            card = parse_card_json(settings.card_file)
            pair_failed_payments(bank)
            match_card_payments(bank, card)
            results = [bank, card]
            for result in results:
                assign_categories(result)

            counts = {"inserted": 0, "updated": 0, "unchanged": 0}
            conn.execute("BEGIN IMMEDIATE")  # one unit of work: all rows or none
            try:
                for result in results:
                    for txn in result.txns:
                        counts[_upsert(conn, txn, run_id)] += 1
                _update_card_account(conn, card)
                # Only a real change moves the data version (and so invalidates caches).
                if counts["inserted"] or counts["updated"]:
                    bump_version(conn)
                data_version = current_version(conn)
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise

            stats = {
                **counts,
                "transactions": sum(len(r.txns) for r in results),
                "data_version": data_version,
                "sources": {r.source: r.summary() for r in results},
            }
            warnings = [w for r in results for w in r.warnings]
            hashes = {r.file_name: r.file_sha256 for r in results}
            conn.execute(
                """UPDATE import_runs SET finished_at = ?, status = 'ok', stats = ?, warnings = ?, file_hashes = ?
                   WHERE id = ?""",
                (_now(), json.dumps(stats), json.dumps(warnings), json.dumps(hashes), run_id),
            )
        except Exception as exc:
            conn.execute(
                "UPDATE import_runs SET finished_at = ?, status = 'failed', error = ? WHERE id = ?",
                (_now(), f"{type(exc).__name__}: {exc}", run_id),
            )
            raise

        return get_run(conn, run_id)


def get_run(conn: sqlite3.Connection, run_id: int) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM import_runs WHERE id = ?", (run_id,)).fetchone()
    return run_to_dict(row)


def _ok(label: str, ok: bool, detail: str) -> dict[str, Any]:
    return {"label": label, "ok": ok, "detail": detail}


def _rupees(paise: int) -> str:
    """Indian digit grouping, like the UI: ₹12,63,996.60."""
    sign, paise = ("-" if paise < 0 else ""), abs(paise)
    whole, frac = divmod(paise, 100)
    digits = str(whole)
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return f"{sign}₹{','.join([*groups, tail])}.{frac:02d}"


def run_checks(stats: dict[str, Any] | None) -> dict[str, list[dict[str, Any]]]:
    """Plain pass/fail checks per file, worked out from the stored run stats.

    These are the cross-checks a reviewer would do by hand: does the cleaned bank
    data still add up to the file's own TOTAL row, and did every card bill payment
    find its other half.
    """
    if not stats:
        return {}
    out: dict[str, list[dict[str, Any]]] = {}
    bank = stats.get("sources", {}).get("bank")
    if bank:
        c, items = bank.get("checks", {}), []
        footer, clean = c.get("footer"), c.get("sum_after_cleaning")
        if footer and clean:
            items.append(_ok("Debits match the TOTAL row", footer["debit"] == clean["debit"],
                             f"{_rupees(clean['debit'])} after cleaning vs {_rupees(footer['debit'])} in the file"))
            items.append(_ok("Credits match the TOTAL row", footer["credit"] == clean["credit"],
                             f"{_rupees(clean['credit'])} vs {_rupees(footer['credit'])}"))
            if footer.get("balance") is not None and c.get("closing_balance") is not None:
                items.append(_ok("Closing balance matches", footer["balance"] == c["closing_balance"],
                                 f"{_rupees(c['closing_balance'])} from the running balance"))
        else:
            items.append(_ok("TOTAL row found", False, "the file had no TOTAL row to check against"))
        out["bank"] = items
    card = stats.get("sources", {}).get("card")
    if card:
        c, items = card.get("checks", {}), []
        bp = c.get("bill_payments")
        if bp:
            unmatched = bp["unmatched_bank"] + bp["unmatched_card"]
            items.append(_ok("Every card bill payment matched in the bank", unmatched == 0,
                             f"{bp['matched']} matched, {unmatched} unmatched; {_rupees(bp['card_total'])} on each side"))
        meta = c.get("card")
        if meta:
            items.append(_ok("Card currency is INR", meta.get("currency") == "INR", f"{meta.get('name')} ••{meta.get('last4')}"))
        out["card"] = items
    return out


def run_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    stats = json.loads(row["stats"]) if row["stats"] else None
    return {
        "id": row["id"],
        "started_at": row["started_at"],
        "finished_at": row["finished_at"],
        "status": row["status"],
        "stats": stats,
        "checks": run_checks(stats),
        "warnings": json.loads(row["warnings"]) if row["warnings"] else [],
        "file_hashes": json.loads(row["file_hashes"]) if row["file_hashes"] else None,
        "error": row["error"],
    }
