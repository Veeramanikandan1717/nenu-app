import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # runs startup, which loads the files
        yield c


def test_meta(client):
    body = client.get("/api/meta").json()
    assert body["transaction_count"] == 804
    assert body["accounts"] == ["bank", "card"]
    assert body["first_month"] == "2025-12" and body["last_month"] == "2026-11"
    assert body["last_import"]["status"] == "ok"


def test_monthly_has_all_twelve_months(client):
    months = client.get("/api/summary/monthly").json()["months"]
    assert [m["month"] for m in months][0::11] == ["2025-12", "2026-11"]
    assert len(months) == 12
    dec = months[0]
    assert dec["income"] == 8543800  # salary 85,000 + interest 438
    assert dec["net"] == dec["income"] - dec["expenses"]


def test_monthly_filters(client):
    one = client.get("/api/summary/monthly", params={"month": "2026-10"}).json()["months"]
    assert len(one) == 1 and one[0]["income"] == 13200000  # salary 92,000 + bonus 40,000

    card = client.get("/api/summary/monthly", params={"account": "card"}).json()["months"]
    assert len(card) == 12 and all(m["income"] == 0 for m in card)  # a card has no income
    assert all(m["expenses"] > 0 for m in card)


@pytest.mark.parametrize(
    "params",
    [{"month": "2026-13"}, {"from": "2026-05", "to": "2026-01"}, {"account": "cash"}],
)
def test_bad_filters_are_rejected(client, params):
    assert client.get("/api/summary/monthly", params=params).status_code == 422


def test_reload_endpoint_keeps_numbers(client):
    before = client.get("/api/summary/monthly").json()
    run = client.post("/api/imports").json()
    assert run["status"] == "ok" and run["stats"]["inserted"] == 0
    assert client.get("/api/summary/monthly").json() == before
