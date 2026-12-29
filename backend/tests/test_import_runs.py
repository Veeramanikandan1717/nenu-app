"""The load history: every run is recorded with its checks, and a repeat load changes nothing."""

from fastapi.testclient import TestClient

from app.importers.pipeline import run_checks
from app.main import app


def test_runs_are_listed_with_checks():
    with TestClient(app) as c:
        c.post("/api/imports")
        runs = c.get("/api/imports").json()
        assert len(runs) >= 2
        latest = runs[0]
        assert latest["status"] == "ok" and latest["id"] > runs[1]["id"]
        # A repeat load inserts and updates nothing.
        assert latest["stats"]["inserted"] == 0 and latest["stats"]["updated"] == 0
        assert latest["stats"]["unchanged"] == 804
        checks = latest["checks"]
        assert [x["ok"] for x in checks["bank"]] == [True, True, True]
        assert all(x["ok"] for x in checks["card"])
        assert "12 matched, 0 unmatched" in checks["card"][0]["detail"]
        assert latest["started_at"] <= latest["finished_at"]


def test_limit_is_validated():
    with TestClient(app) as c:
        assert len(c.get("/api/imports", params={"limit": 1}).json()) == 1
        for bad in (0, -1, 101):
            assert c.get("/api/imports", params={"limit": bad}).status_code == 422


def test_checks_fail_when_numbers_disagree():
    stats = {
        "sources": {
            "bank": {"checks": {"footer": {"debit": 100, "credit": 50, "balance": 10},
                                "sum_after_cleaning": {"debit": 99, "credit": 50}, "closing_balance": 10}},
            "card": {"checks": {"bill_payments": {"matched": 1, "unmatched_bank": 1, "unmatched_card": 0,
                                                  "bank_total": 1, "card_total": 1}}},
        }
    }
    out = run_checks(stats)
    assert [x["ok"] for x in out["bank"]] == [False, True, True]
    assert out["card"][0]["ok"] is False
    assert run_checks(None) == {}


def test_rupees_use_indian_grouping():
    from app.importers.pipeline import _rupees

    assert _rupees(126399660) == "₹12,63,996.60"
    assert _rupees(43001465) == "₹4,30,014.65"
    assert _rupees(9500) == "₹95.00"
    assert _rupees(5) == "₹0.05"
    assert _rupees(-12345678) == "-₹1,23,456.78"
