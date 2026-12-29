"""Shapes shared by all importers."""

from dataclasses import dataclass, field
from datetime import date
from typing import Any


@dataclass
class Txn:
    """One clean transaction, whatever file it came from."""

    id: str  # 'bank:<Ref No>' / 'card:<id>'
    account: str  # 'bank' | 'card'
    txn_date: date  # date used for reporting (Indian time)
    description: str  # text as in the file
    amount: int  # signed paise, + in / - out
    kind: str  # income | expense | transfer | investment | excluded
    raw: dict[str, Any]
    line: int  # line (bank) or position (card) in the source file
    source_type: str  # 'bank_csv' | 'card_json'
    source_kind: str  # bank channel (UPI, POS, ...) or card type (charge, refund, ...)
    merchant: str = ""  # cleaned name
    value_date: date | None = None  # bank only
    posted_at: str | None = None  # card only, as given (with offset)
    original_label: str | None = None  # card only
    quality: str = "ok"  # ok | fixed | needs_review
    linked_id: str | None = None
    auto_category: str | None = None  # set by categorize/rules.py
    category_source: str | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def month(self) -> str:
        return self.txn_date.strftime("%Y-%m")

    def flag(self, quality: str, note: str) -> None:
        """Record why a row is not plain 'ok'. needs_review outranks fixed."""
        self.notes.append(note)
        if quality == "needs_review" or (quality == "fixed" and self.quality == "ok"):
            self.quality = quality


@dataclass
class ParseResult:
    source: str
    file_name: str = ""
    file_sha256: str = ""
    txns: list[Txn] = field(default_factory=list)
    rows_read: int = 0
    duplicates: int = 0
    skipped: int = 0
    warnings: list[dict[str, Any]] = field(default_factory=list)
    checks: dict[str, Any] = field(default_factory=dict)  # e.g. footer totals vs our sums

    def warn(self, line: int | None, message: str) -> None:
        self.warnings.append({"source": self.source, "line": line, "message": message})

    def summary(self) -> dict[str, Any]:
        quality = {"ok": 0, "fixed": 0, "needs_review": 0}
        for t in self.txns:
            quality[t.quality] += 1
        return {
            "file": self.file_name,
            "sha256": self.file_sha256,
            "rows_read": self.rows_read,
            "kept": len(self.txns),
            "duplicates": self.duplicates,
            "skipped": self.skipped,
            "quality": quality,
            "checks": self.checks,
        }
