"""Every transaction gets exactly one category, and the automatic one agrees with the importer."""

from datetime import date

import pytest

from app import db
from app.categorize.categories import BY_NAME, CATEGORIES
from app.categorize.rules import auto_category, categorize
from app.config import Settings
from app.importers.pipeline import run_import
from app.importers.records import Txn
from app.queries.dashboard import dashboard
from app.queries.filters import Filters


def txn(**kw):
    base = dict(id="card:x", account="card", txn_date=date(2026, 5, 1), description="SOMETHING NEW",
                amount=-1000, kind="expense", raw={}, line=1, source_type="card_json", source_kind="charge",
                merchant="Something New")  # fmt: skip
    return Txn(**{**base, **kw})


@pytest.fixture(scope="module")
def real(tmp_path_factory):
    from conftest import DATA_DIR

    tmp = tmp_path_factory.mktemp("cat")
    settings = Settings(data_dir=DATA_DIR, db_path=tmp / "c.db", static_dir=tmp)
    with db.connection(settings.db_path) as conn:
        db.init_db(conn)
        run = run_import(conn, settings)
        yield conn, run


def test_category_list_is_consistent():
    assert len({c.name for c in CATEGORIES}) == len(CATEGORIES)
    assert {c.group for c in CATEGORIES} == {"income", "spending", "not_counted"}
    assert BY_NAME["Failed payment"].kind == "excluded"


def test_every_real_transaction_has_a_known_category(real):
    conn, _ = real
    rows = conn.execute("SELECT category, auto_kind, kind FROM v_transactions").fetchall()
    assert len(rows) == 804
    assert all(r["category"] in BY_NAME for r in rows)
    # Before any correction the category implies exactly the importer's kind.
    assert all(r["kind"] == r["auto_kind"] for r in rows)


def test_rules_cover_the_real_files(real):
    conn, run = real
    sources = dict(conn.execute("SELECT category_source = 'default', COUNT(*) FROM v_transactions GROUP BY 1"))
    assert sources == {0: 804}  # nothing fell through to "Other / needs review"
    card = run["stats"]["sources"]["card"]["checks"]
    assert card["label_disagreements"]["Streamflix: label ENTERTAINMENT -> ours Subscriptions"] == 12


def test_category_totals_reconcile_with_expenses(real):
    conn, _ = real
    for f in (Filters(), Filters(account="card"), Filters(month_from="2026-05", month_to="2026-05")):
        d = dashboard(conn, f)
        assert sum(c["expenses"] for c in d["categories"]) == d["totals"]["expenses"]
    top = dashboard(conn, Filters())["categories"][0]
    assert top == {"category": "Rent", "expenses": 30000000, "count": 12}


@pytest.mark.parametrize(
    "kw, category, why",
    [
        (dict(kind="transfer"), "Transfer", "kind: transfer"),
        (dict(kind="investment"), "Investments", "kind: investment"),
        (dict(kind="excluded"), "Failed payment", "kind: excluded"),
        (dict(kind="income", amount=1, source_kind="INTEREST"), "Interest", "line: interest credit"),
        (dict(kind="income", amount=1, description="NEFT CR-X-SALARY"), "Salary", "description: salary/bonus"),
        (dict(kind="income", amount=1), "Other income", "kind: income"),
        (dict(source_kind="fee"), "Fees & charges", "line: fee"),
        (dict(merchant="Tea Point"), "Eating out", "merchant: Tea Point"),
        (dict(source_kind="IMPS", description="IMPS-1-NEW LANDLORD-RENT JAN"), "Rent", "description: rent"),
        (dict(original_label="GROCERY"), "Groceries", "card label: GROCERY"),
    ],
)
def test_rule_order(kw, category, why):
    assert auto_category(txn(**kw)) == (category, why)


def test_unknown_merchant_without_label_needs_review():
    t = txn()
    assert categorize(t) == ("Other", "default")
    assert t.quality == "needs_review"
