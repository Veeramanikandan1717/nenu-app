"""Parse the bank savings-account CSV export.

What this file does about the dirty lines (see PLAN.md §3):
- amounts like "1,234.50" -> integer paise
- DD/MM/YYYY dates; a Txn Date that is not a real date (31/02/2026) falls back to Value Date
- an unreadable amount ("--") is worked out from the change in the running balance
- the TOTAL footer row is skipped, but its sums are kept as a cross-check
- an exact repeat of a Ref No is a duplicate export line and is dropped
- every kept line is checked against the running balance
"""

import csv
import hashlib
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .merchants import parse_bank_description
from .records import ParseResult, Txn

HEADER = ["Txn Date", "Value Date", "Description", "Ref No", "Debit", "Credit", "Balance"]


class BadAmount(ValueError):
    pass


def parse_amount(text: str) -> int | None:
    """'1,234.50' -> 123450 paise. Empty -> None. Anything else unreadable -> BadAmount."""
    s = (text or "").strip().replace(",", "")
    if not s:
        return None
    try:
        value = Decimal(s)
    except InvalidOperation as exc:
        raise BadAmount(text) from exc
    paise = value * 100
    if paise != paise.to_integral_value():
        raise BadAmount(text)
    return int(paise)


def parse_date(text: str) -> date | None:
    """'31/12/2025' -> date. Not a real date -> None."""
    try:
        return datetime.strptime((text or "").strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def classify(description: str, amount: int) -> str:
    """Decide whether a bank line is income, expense, transfer, investment or excluded.

    Failed payments are paired with their reversal later (pipeline), because
    that needs to look at two lines together.
    """
    d = description.upper()
    if d.startswith("REV-"):
        return "excluded"
    if d.startswith("BILLPAY DR-") and "CREDIT CARD" in d:
        return "transfer"  # paying the card bill; the card purchases are counted on the card
    if d.startswith(("TRF TO OWN", "TRF FROM OWN")):
        return "transfer"
    if d.startswith("ACH D-") and "MUTUAL FUND" in d:
        return "investment"
    if amount > 0:
        # Money back from a person or a shop over UPI is a refund / share of a bill:
        # it lowers spending instead of counting as income (decision D8).
        if d.startswith("UPI"):
            return "expense"
        return "income"
    return "expense"


def parse_bank_csv(path: Path) -> ParseResult:
    result = ParseResult(source="bank", file_name=path.name, file_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    seen: dict[str, tuple[list[str], int]] = {}
    prev_balance: int | None = None
    sum_debit_as_given = 0
    sum_credit_as_given = 0

    # utf-8-sig drops a byte-order mark if there is one; newline="" lets csv handle CRLF.
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = [h.strip() for h in next(reader)]
        if header != HEADER:
            raise ValueError(f"Unexpected bank CSV header: {header}")

        for line, row in enumerate(reader, start=2):
            if not any(cell.strip() for cell in row):
                continue
            result.rows_read += 1
            if len(row) != len(HEADER):
                result.skipped += 1
                result.warn(line, f"expected {len(HEADER)} columns, found {len(row)}; line skipped")
                continue

            txn_s, value_s, desc, ref, debit_s, credit_s, balance_s = (c.strip() for c in row)

            # Footer: keep its totals for a cross-check, don't import it.
            if desc.upper() == "TOTAL" and not txn_s and not ref:
                result.skipped += 1
                result.checks["footer"] = {
                    "debit": _safe_amount(debit_s),
                    "credit": _safe_amount(credit_s),
                    "balance": _safe_amount(balance_s),
                }
                continue

            sum_debit_as_given += _safe_amount(debit_s) or 0
            sum_credit_as_given += _safe_amount(credit_s) or 0

            # Duplicate export line: same Ref No, same content.
            if ref in seen:
                first_row, first_line = seen[ref]
                result.duplicates += 1
                if [c.strip() for c in first_row] == [c.strip() for c in row]:
                    result.warn(line, f"exact duplicate of line {first_line} (Ref No {ref}); dropped")
                else:
                    result.warn(line, f"Ref No {ref} already used on line {first_line} with different content; dropped")
                continue
            seen[ref] = (row, line)

            notes: list[str] = []  # repairs made to this line (quality 'fixed')

            # Date
            value_date = parse_date(value_s)
            txn_date = parse_date(txn_s)
            if txn_date is None:
                txn_date = parse_date(value_s)
                if txn_date is None:
                    result.skipped += 1
                    result.warn(line, f"neither Txn Date '{txn_s}' nor Value Date '{value_s}' is a date; line skipped")
                    continue
                notes.append(f"Txn Date '{txn_s}' is not a real date; used Value Date {value_s}")

            # Amount
            try:
                balance = parse_amount(balance_s)
            except BadAmount:
                balance = None
            try:
                debit = parse_amount(debit_s)
                credit = parse_amount(credit_s)
                readable = debit is not None or credit is not None
            except BadAmount:
                readable = False

            if readable:
                amount = (credit or 0) - (debit or 0)
            elif balance is not None and prev_balance is not None:
                amount = balance - prev_balance
                notes.append(
                    f"amount '{debit_s or credit_s}' unreadable; "
                    f"worked out {abs(amount) / 100:.2f} from the running balance"
                )
            else:
                result.skipped += 1
                result.warn(line, "amount unreadable and no running balance to work it out; line skipped")
                continue

            # Running balance check
            if balance is not None and prev_balance is not None and prev_balance + amount != balance:
                result.warn(
                    line,
                    f"balance {balance / 100:.2f} does not follow from previous "
                    f"{prev_balance / 100:.2f} and amount {amount / 100:.2f}",
                )
            if balance is not None:
                prev_balance = balance

            channel, merchant = parse_bank_description(desc)
            txn = Txn(
                id=f"bank:{ref}",
                account="bank",
                txn_date=txn_date,
                description=desc,
                amount=amount,
                kind=classify(desc, amount),
                raw=dict(zip(HEADER, row)),  # original text, incl. the invalid Txn Date
                line=line,
                source_type="bank_csv",
                source_kind=channel,
                merchant=merchant,
                value_date=value_date,
            )
            for note in notes:
                txn.flag("fixed", note)
                result.warn(line, note)
            result.txns.append(txn)

    result.checks["sum_as_given"] = {"debit": sum_debit_as_given, "credit": sum_credit_as_given}
    result.checks["sum_after_cleaning"] = {
        "debit": -sum(t.amount for t in result.txns if t.amount < 0),
        "credit": sum(t.amount for t in result.txns if t.amount > 0),
    }
    result.checks["closing_balance"] = prev_balance
    return result


def _safe_amount(text: str) -> int | None:
    try:
        return parse_amount(text)
    except BadAmount:
        return None
