import json
from datetime import date

import pytest

from app.importers.card_json import parse_card_json


@pytest.fixture(scope="module")
def real():
    from conftest import DATA_DIR

    return parse_card_json(DATA_DIR / "credit-card.json")


def write(tmp_path, entries, card=None):
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"card": card or {"last4": "7788", "currency": "INR"}, "transactions": entries}))
    return f


def entry(**kw):
    base = {"id": "ctx_1", "posted_at": "2026-05-01T10:00:00+05:30", "merchant": "GREEN BOWL",
            "amount_minor": 54500, "type": "charge", "label": "FOOD_AND_DRINK"}  # fmt: skip
    return {**base, **kw}


def test_real_file_counts(real):
    assert real.rows_read == 321
    assert len(real.txns) == 320
    assert real.duplicates == 1  # ctx_eefdeaa0
    assert sum(1 for t in real.txns if t.original_label is None) == 39
    assert real.checks["card"]["last4"] == "7788"


def test_type_decides_direction(real):
    kinds = {t.source_kind: (t.kind, t.amount > 0) for t in real.txns}
    assert kinds["charge"] == ("expense", False)
    assert kinds["fee"] == ("expense", False)
    assert kinds["refund"] == ("expense", True)  # money back lowers spending
    assert kinds["payment"] == ("transfer", True)


def test_paise_are_kept_exact(real):
    t = next(t for t in real.txns if t.id == "card:ctx_a600ca90")
    assert t.amount == -54500  # ₹545.00
    refund = next(t for t in real.txns if t.id == "card:ctx_390e8573")
    assert refund.amount == 371400 and refund.merchant == "Style Street"


def test_date_is_taken_in_indian_time(tmp_path):
    # 00:30 IST on 1 Dec is still 30 Nov in UTC; it must count in December.
    r = parse_card_json(write(tmp_path, [entry(posted_at="2025-12-01T00:30:00+05:30")]))
    assert r.txns[0].txn_date == date(2025, 12, 1)
    r = parse_card_json(write(tmp_path, [entry(posted_at="2025-11-30T19:30:00+00:00")]))
    assert r.txns[0].txn_date == date(2025, 12, 1)


@pytest.mark.parametrize(
    "bad, reason",
    [
        ({"id": ""}, "missing id"),
        ({"merchant": None}, "missing merchant"),
        ({"amount_minor": "545.00"}, "not a whole number"),
        ({"amount_minor": True}, "not a whole number"),
        ({"type": "cashback"}, "unsupported type"),
        ({"posted_at": "2026-05-01"}, "no time zone"),
        ({"posted_at": "yesterday"}, "not a timestamp"),
    ],
)
def test_invalid_entries_are_skipped_with_reason(tmp_path, bad, reason):
    r = parse_card_json(write(tmp_path, [entry(**bad), entry(id="ctx_ok")]))
    assert [t.id for t in r.txns] == ["card:ctx_ok"]
    assert r.skipped == 1 and reason in r.warnings[0]["message"]


def test_sign_disagreeing_with_type_is_flagged(tmp_path):
    r = parse_card_json(write(tmp_path, [entry(amount_minor=-54500)]))
    t = r.txns[0]
    assert t.amount == -54500 and t.quality == "needs_review"


def test_reused_id_with_other_content_is_dropped(tmp_path):
    r = parse_card_json(write(tmp_path, [entry(), entry(amount_minor=1)]))
    assert len(r.txns) == 1 and r.duplicates == 1
    assert "different content" in r.warnings[0]["message"]


def test_non_inr_card_is_refused(tmp_path):
    with pytest.raises(ValueError):
        parse_card_json(write(tmp_path, [entry()], card={"currency": "USD"}))
