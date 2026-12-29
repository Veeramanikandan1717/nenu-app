"""API response shapes. All money is integer paise (₹1.00 = 100)."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class MonthPoint(BaseModel):
    month: str  # YYYY-MM
    income: int
    expenses: int
    net: int


class MonthlySummary(BaseModel):
    currency: Literal["INR"] = "INR"
    unit: Literal["paise"] = "paise"
    months: list[MonthPoint]


class ImportWarning(BaseModel):
    source: str
    line: int | None
    message: str


class RunCheck(BaseModel):
    label: str
    ok: bool
    detail: str


class ImportRun(BaseModel):
    id: int
    started_at: str
    finished_at: str | None
    status: Literal["running", "ok", "failed"]
    stats: dict[str, Any] | None
    warnings: list[ImportWarning]
    file_hashes: dict[str, str] | None = None
    checks: dict[str, list[RunCheck]] = {}
    error: str | None


class CacheStats(BaseModel):
    entries: int
    max_entries: int
    hits: int
    misses: int


class AccountInfo(BaseModel):
    id: str
    name: str
    type: str
    last4: str | None


class Meta(BaseModel):
    accounts: list[str]
    account_details: list[AccountInfo]
    first_month: str | None
    last_month: str | None
    transaction_count: int
    data_version: int  # goes up when stored data changes; part of every cache key
    last_import: ImportRun | None
    cache: CacheStats


class Period(BaseModel):
    from_: str = Field(alias="from", serialization_alias="from")
    to: str
    months: int

    model_config = {"populate_by_name": True}


class Totals(BaseModel):
    income: int
    expenses: int  # net of refunds = expenses_gross - refunds
    expenses_gross: int
    refunds: int
    invested: int
    net: int  # income - expenses
    transaction_count: int


class PreviousPeriod(BaseModel):
    from_: str = Field(alias="from", serialization_alias="from")
    to: str
    complete: bool  # False if the data starts inside that period
    income: int
    expenses: int
    net: int

    model_config = {"populate_by_name": True}


class AccountSplit(BaseModel):
    account: str
    name: str
    type: str
    last4: str | None
    expenses: int
    expense_count: int


class CategoryTotal(BaseModel):
    category: str
    expenses: int
    count: int


class MerchantTotal(BaseModel):
    merchant: str
    count: int
    expenses: int


class NotCounted(BaseModel):
    card_bill_payments: int  # shown once even though it is in both files
    bank_bill_payments: int
    card_payments_received: int
    own_transfers_out: int
    own_transfers_in: int
    investments: int
    failed_payments: int
    failed_amount: int


class Dashboard(BaseModel):
    currency: Literal["INR"] = "INR"
    unit: Literal["paise"] = "paise"
    period: Period | None
    totals: Totals
    previous: PreviousPeriod | None
    monthly: list[MonthPoint]
    accounts: list[AccountSplit]
    categories: list[CategoryTotal]
    top_merchants: list[MerchantTotal]
    not_counted: NotCounted


class CategoryInfo(BaseModel):
    name: str
    group: Literal["income", "spending", "not_counted"]
    kind: str
    money_in_only: bool
    count: int


class CategoryUpdate(BaseModel):
    category: str = Field(min_length=1, max_length=64)


class CategoryChange(BaseModel):
    action: Literal["set", "reset"]
    old_category: str
    new_category: str
    changed_at: str


class Transaction(BaseModel):
    id: str
    account: str
    date: str
    month: str
    description: str
    merchant: str | None
    reference: str  # bank Ref No or card id
    amount: int  # signed paise, + in / - out
    kind: str  # effective: follows the category
    category: str
    category_group: str | None
    auto_category: str | None
    auto_kind: str
    category_source: str | None  # why the automatic category was chosen
    user_changed: bool
    user_changed_at: str | None
    quality: Literal["ok", "fixed", "needs_review"]
    notes: list[str]
    source_type: str | None
    source_kind: str | None
    value_date: str | None
    posted_at: str | None
    original_label: str | None
    linked_id: str | None


class TransactionDetail(Transaction):
    raw: dict[str, Any]
    history: list[CategoryChange]


class TransactionPage(BaseModel):
    items: list[Transaction]
    total: int  # rows matching the filters, across all pages
    page: int
    page_size: int
    pages: int
    money_in: int  # paise, all matching rows
    money_out: int  # paise, positive number
    sort: str
    order: Literal["asc", "desc"]
