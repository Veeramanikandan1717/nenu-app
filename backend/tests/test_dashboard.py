"""Dashboard numbers: a hand-calculated sample, and reconciliation on the real files."""

import json

import pytest

from app import db
from app.config import Settings
from app.importers.pipeline import run_import
from app.queries.dashboard import dashboard
from app.queries.filters import Filters

BANK = (
    "Txn Date,Value Date,Description,Ref No,Debit,Credit,Balance\r\n"
    '01/12/2025,01/12/2025,NEFT CR-ACME-SALARY DEC 2025-N1,1,,"1,000.00","1,000.00"\r\n'
    "02/12/2025,02/12/2025,UPI-TEA POINT-tp@okbank-1,2,100.00,,900.00\r\n"
    "03/12/2025,03/12/2025,UPI/CR/9/P FRIEND/okbank/share,3,,40.00,940.00\r\n"
    "04/12/2025,04/12/2025,ACH D- INDEXGROW MUTUAL FUND-SIP-1,4,200.00,,740.00\r\n"
    "05/12/2025,05/12/2025,BILLPAY DR-MTB CREDIT CARD XX7788,5,300.00,,440.00\r\n"
    "06/12/2025,06/12/2025,UPI-FUEL STATION 21-fs@okbank-2,6,50.00,,390.00\r\n"
    "06/12/2025,06/12/2025,REV-UPI/77/FUEL STATION 21/PAYMENT FAILED,7,,50.00,440.00\r\n"
    "02/01/2026,02/01/2026,TRF TO OWN A/C XX5521,8,100.00,,340.00\r\n"
    ',,TOTAL,,800.00,"1,090.00",340.00\r\n'
)
CARD = {
    "card": {"name": "Test Card", "last4": "7788", "currency": "INR"},
    "transactions": [
        {"id": "c4", "posted_at": "2026-01-05T09:00:00+05:30", "merchant": "ANNUAL FEE", "amount_minor": 1000, "type": "fee", "label": None},
        {"id": "c3", "posted_at": "2025-12-12T09:00:00+05:30", "merchant": "STYLE STREET", "amount_minor": -5000, "type": "refund", "label": "SHOPPING"},
        {"id": "c2", "posted_at": "2025-12-10T09:00:00+05:30", "merchant": "STYLE STREET", "amount_minor": 25000, "type": "charge", "label": "SHOPPING"},
        {"id": "c1", "posted_at": "2025-12-06T09:00:00+05:30", "merchant": "PAYMENT RECEIVED - THANK YOU", "amount_minor": -30000, "type": "payment", "label": None},
    ],
}  # fmt: skip


@pytest.fixture
def sample(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / "bank-account.csv").write_bytes(BANK.encode())
    (data / "credit-card.json").write_text(json.dumps(CARD))
    settings = Settings(data_dir=data, db_path=tmp_path / "s.db", static_dir=tmp_path)
    with db.connection(settings.db_path) as conn:
        db.init_db(conn)
        run = run_import(conn, settings)
        yield conn, run


def test_hand_calculated_sample(sample):
    conn, run = sample
    assert run["warnings"] == []  # balances chain, all pairs match
    d = dashboard(conn, Filters())

    assert d["totals"] == {
        "income": 100000,  # salary 1,000.00
        "expenses": 27000,  # tea 100 - friend 40 + charge 250 - refund 50 + fee 10 = 270.00
        "expenses_gross": 36000,  # 100 + 250 + 10
        "refunds": 9000,  # 40 + 50
        "invested": 20000,  # SIP 200 (not an expense)
        "net": 73000,  # 1,000 - 270
        "transaction_count": 12,
    }
    assert [(m["month"], m["income"], m["expenses"]) for m in d["monthly"]] == [
        ("2025-12", 100000, 26000),
        ("2026-01", 0, 1000),
    ]
    assert {a["account"]: a["expenses"] for a in d["accounts"]} == {"bank": 6000, "card": 21000}
    nc = d["not_counted"]
    assert nc["card_bill_payments"] == 30000  # once, although it is in both files
    assert nc["own_transfers_out"] == 10000
    assert (nc["failed_payments"], nc["failed_amount"]) == (1, 5000)
    assert d["top_merchants"][0] == {"merchant": "Style Street", "count": 2, "expenses": 20000}


def test_filters_change_the_numbers(sample):
    conn, _ = sample
    card = dashboard(conn, Filters(account="card"))
    assert card["totals"]["income"] == 0 and card["totals"]["expenses"] == 21000
    assert card["not_counted"]["card_bill_payments"] == 30000  # card side
    jan = dashboard(conn, Filters(month_from="2026-01", month_to="2026-01"))
    assert jan["totals"]["expenses"] == 1000
    assert jan["previous"] == {"from": "2025-12", "to": "2025-12", "complete": True,
                               "income": 100000, "expenses": 26000, "net": 74000}  # fmt: skip


def test_bill_payment_is_linked_both_ways(sample):
    conn, _ = sample
    rows = dict(conn.execute("SELECT id, linked_id FROM transactions WHERE kind = 'transfer' AND linked_id IS NOT NULL"))
    assert rows == {"bank:5": "card:c1", "card:c1": "bank:5"}


# --- real files ----------------------------------------------------------------

@pytest.fixture(scope="module")
def real(tmp_path_factory):
    from conftest import DATA_DIR

    tmp = tmp_path_factory.mktemp("real")
    settings = Settings(data_dir=DATA_DIR, db_path=tmp / "r.db", static_dir=tmp)
    with db.connection(settings.db_path) as conn:
        db.init_db(conn)
        run = run_import(conn, settings)
        yield conn, run


def test_real_totals_reconcile(real):
    conn, _ = real
    d = dashboard(conn, Filters())
    t = d["totals"]
    assert t["expenses"] == t["expenses_gross"] - t["refunds"]
    assert t["net"] == t["income"] - t["expenses"]
    assert sum(m["income"] for m in d["monthly"]) == t["income"]
    assert sum(m["expenses"] for m in d["monthly"]) == t["expenses"]
    assert sum(a["expenses"] for a in d["accounts"]) == t["expenses"]


def test_real_known_values(real):
    conn, run = real
    d = dashboard(conn, Filters())
    assert d["totals"]["income"] == 111797900  # 12 salaries + bonus + 4 interest credits
    assert d["totals"]["invested"] == 12000000  # 12 x SIP 10,000
    assert d["not_counted"]["card_bill_payments"] == 43001465
    bp = run["stats"]["sources"]["card"]["checks"]["bill_payments"]
    assert bp == {"bank_total": 43001465, "card_total": 43001465, "matched": 12, "unmatched_bank": 0, "unmatched_card": 0}


def test_card_account_named_from_file(real):
    conn, _ = real
    row = conn.execute("SELECT name, last4, institution FROM accounts WHERE id = 'card'").fetchone()
    assert tuple(row) == ("Credit card ••7788", "7788", "Meridian Test Bank Credit Card")
