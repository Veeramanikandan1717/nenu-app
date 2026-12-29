from datetime import date

import pytest

from app.importers.bank_csv import BadAmount, classify, parse_amount, parse_bank_csv
from app.importers.pipeline import pair_failed_payments

HEADER = "Txn Date,Value Date,Description,Ref No,Debit,Credit,Balance\n"


@pytest.fixture(scope="module")
def real(request):
    from conftest import DATA_DIR

    result = parse_bank_csv(DATA_DIR / "bank-account.csv")
    pair_failed_payments(result)
    return result


def by_id(result, txn_id):
    return next(t for t in result.txns if t.id == txn_id)


# --- small units -------------------------------------------------------------

@pytest.mark.parametrize(
    "text, paise",
    [("85,000.00", 8500000), ("17.70", 1770), ("491.25", 49125), ("1,26,399.60", 12639960), ("", None), ("  ", None)],
)
def test_parse_amount(text, paise):
    assert parse_amount(text) == paise


@pytest.mark.parametrize("text", ["--", "abc", "1.234"])
def test_parse_amount_rejects_garbage(text):
    with pytest.raises(BadAmount):
        parse_amount(text)


@pytest.mark.parametrize(
    "description, amount, kind",
    [
        ("NEFT CR-EXAMPLE SOFTWARE PVT LTD-SALARY DEC 2025-N522798622", 8500000, "income"),
        ("NEFT CR-EXAMPLE SOFTWARE PVT LTD-ANNUAL BONUS-N774410935", 4000000, "income"),
        ("INTEREST CREDIT", 43800, "income"),
        ("BILLPAY DR-MTB CREDIT CARD XX7788", -1846000, "transfer"),
        ("TRF TO OWN A/C XX5521", -800000, "transfer"),
        ("TRF FROM OWN A/C XX5521", 1000000, "transfer"),
        ("ACH D- INDEXGROW MUTUAL FUND-SIP-00998877", -1000000, "investment"),
        ("UPI/CR/486559686957/P FRIEND/okbank/dinner", 65000, "expense"),  # money back lowers spending
        ("UPI-K COLLEAGUE-kcolleague@okbank-212053961855", 40000, "expense"),
        ("REV-UPI/436896166284/FUEL STATION 21/PAYMENT FAILED", 150000, "excluded"),
        ("ACH D- SECURE LIFE INSURANCE-POLICY 551020", -1850000, "expense"),
        ("ATM WDL 007731 LAKE VIEW", -300000, "expense"),
    ],
)
def test_classify(description, amount, kind):
    assert classify(description, amount) == kind


def test_unreadable_amount_without_previous_balance_is_skipped(tmp_path):
    f = tmp_path / "b.csv"
    f.write_text(HEADER + '01/12/2025,01/12/2025,UPI-TEA POINT-x,1,--,,"100.00"\n')
    result = parse_bank_csv(f)
    assert result.txns == [] and result.skipped == 1


def test_conflicting_ref_no_is_dropped_with_warning(tmp_path):
    f = tmp_path / "b.csv"
    f.write_text(
        HEADER
        + '01/12/2025,01/12/2025,A,1,10.00,,"90.00"\n'
        + '01/12/2025,01/12/2025,B,1,20.00,,"70.00"\n'
    )
    result = parse_bank_csv(f)
    assert len(result.txns) == 1 and result.duplicates == 1
    assert "different content" in result.warnings[0]["message"]


# --- the real file -----------------------------------------------------------

def test_real_file_counts(real):
    assert real.rows_read == 487  # 486 lines + TOTAL footer
    assert len(real.txns) == 484  # 2 duplicates dropped
    assert real.duplicates == 2
    assert real.summary()["quality"] == {"ok": 482, "fixed": 2, "needs_review": 0}  # bad date, unreadable amount


def test_cleaned_sums_match_the_banks_own_footer(real):
    footer = real.checks["footer"]
    cleaned = real.checks["sum_after_cleaning"]
    assert cleaned["debit"] == footer["debit"] == 126399660
    assert cleaned["credit"] == footer["credit"]
    assert real.checks["closing_balance"] == footer["balance"]


def test_every_line_follows_from_the_running_balance(real):
    assert not [w for w in real.warnings if "does not follow" in w["message"]]


def test_invalid_txn_date_uses_value_date(real):
    t = by_id(real, "bank:520102325")
    assert t.txn_date == date(2026, 3, 1) and t.value_date == date(2026, 3, 1)
    assert t.raw["Txn Date"] == "31/02/2026"  # original text kept
    assert t.quality == "fixed"


def test_missing_amount_comes_from_balance(real):
    t = by_id(real, "bank:520106056")
    assert t.amount == -9500 and t.kind == "expense" and t.quality == "fixed"
    assert t.raw["Debit"] == "--"


def test_failed_payments_and_reversals_are_excluded(real):
    excluded = {t.id for t in real.txns if t.kind == "excluded"}
    assert excluded == {
        "bank:520101765", "bank:520101782",  # Fuel Station 21, 09/02
        "bank:520105796", "bank:520105802",  # QuickCab, 21/06
        "bank:520107739", "bank:520107751",  # Fresh Mart, 03/09
    }


def test_kind_counts(real):
    from collections import Counter

    assert Counter(t.kind for t in real.txns) == {
        "expense": 429,
        "transfer": 20,  # 12 card bills + 8 own-account transfers
        "income": 17,  # 12 salaries + bonus + 4 interest
        "investment": 12,  # monthly SIP
        "excluded": 6,
    }
