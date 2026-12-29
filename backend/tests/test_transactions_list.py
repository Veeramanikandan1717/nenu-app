"""The transaction list: filters agree with the dashboard, sorting is server-side and stable, paging is exact."""

import pytest
from fastapi.testclient import TestClient

import app.db as app_db
from app.config import Settings
from app.main import app


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    from conftest import DATA_DIR

    tmp = tmp_path_factory.mktemp("list")
    original = app_db.settings
    app_db.settings = Settings(data_dir=DATA_DIR, db_path=tmp / "list.db", static_dir=tmp)
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app_db.settings = original


def page(client, **params):
    r = client.get("/api/transactions", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def all_rows(client, **params):
    first = page(client, page_size=200, **params)
    rows = list(first["items"])
    for n in range(2, first["pages"] + 1):
        rows += page(client, page_size=200, page=n, **params)["items"]
    return rows


def test_defaults(client):
    body = page(client)
    assert body["total"] == 804
    assert (body["page"], body["page_size"], body["pages"]) == (1, 50, 17)
    assert len(body["items"]) == 50
    assert (body["sort"], body["order"]) == ("date", "desc")
    dates = [t["date"] for t in body["items"]]
    assert dates == sorted(dates, reverse=True)


def test_pages_cover_every_row_once(client):
    ids = [t["id"] for t in all_rows(client, sort="category", order="asc")]
    assert len(ids) == 804 == len(set(ids))


def test_last_page_and_past_the_end(client):
    body = page(client, page=17)
    assert len(body["items"]) == 804 - 16 * 50
    assert page(client, page=18)["items"] == []


@pytest.mark.parametrize("sort", ["date", "amount", "description", "merchant", "category", "account"])
@pytest.mark.parametrize("order", ["asc", "desc"])
def test_sorting_is_over_all_rows_and_stable(client, sort, order):
    rows = all_rows(client, sort=sort, order=order)
    key = {
        "date": lambda t: t["date"],
        "amount": lambda t: t["amount"],
        "description": lambda t: t["description"].lower(),
        "merchant": lambda t: (t["merchant"] or t["description"]).lower(),
        "category": lambda t: t["category"].lower(),
        "account": lambda t: t["account"],
    }[sort]
    values = [key(t) for t in rows]
    assert values == sorted(values, reverse=order == "desc")
    # Same request twice gives the same order (id tie-breaker).
    assert [t["id"] for t in rows] == [t["id"] for t in all_rows(client, sort=sort, order=order)]


def test_month_and_category_match_the_dashboard(client):
    """A click-through shows exactly the rows behind the dashboard number."""
    dash = client.get("/api/dashboard", params={"month": "2026-05"}).json()
    for cat in dash["categories"]:
        rows = all_rows(client, month="2026-05", category=cat["category"])
        assert -sum(t["amount"] for t in rows) == cat["expenses"], cat["category"]
        assert len(rows) == cat["count"]
    expense_rows = all_rows(client, month="2026-05", kind="expense")
    assert -sum(t["amount"] for t in expense_rows) == dash["totals"]["expenses"]
    income_rows = all_rows(client, month="2026-05", kind="income")
    assert sum(t["amount"] for t in income_rows) == dash["totals"]["income"]


def test_account_and_period_filters(client):
    rows = all_rows(client, account="card", **{"from": "2026-09", "to": "2026-11"})
    assert rows and all(t["account"] == "card" and "2026-09" <= t["month"] <= "2026-11" for t in rows)


def test_money_in_and_out_cover_all_matching_rows(client):
    body = page(client, page_size=5, account="bank")
    rows = all_rows(client, account="bank")
    assert body["money_in"] == sum(t["amount"] for t in rows if t["amount"] > 0)
    assert body["money_out"] == -sum(t["amount"] for t in rows if t["amount"] < 0)


def test_direction_finds_refunds(client):
    rows = all_rows(client, kind="expense", direction="in")
    assert rows and all(t["amount"] > 0 for t in rows)
    assert any(t["source_kind"] == "refund" for t in rows)


def test_search(client):
    rows = all_rows(client, q="tea point")
    assert rows and all("tea" in (t["merchant"] or t["description"]).lower() for t in rows)
    # case-insensitive
    assert page(client, q="TEA POINT")["total"] == len(rows)
    # exact reference
    hit = page(client, q="520100216")["items"]
    assert [t["id"] for t in hit] == ["bank:520100216"]
    # LIKE wildcards are matched literally
    assert page(client, q="%")["total"] == 0
    assert page(client, q="_")["total"] == 0
    # blank search = no search
    assert page(client, q="   ")["total"] == 804


def test_quality_filter(client):
    issues = all_rows(client, quality="issues")
    assert len(issues) == 2 and all(t["quality"] != "ok" and t["notes"] for t in issues)
    assert page(client, quality="ok")["total"] == 804 - 2


def test_changed_filter_follows_corrections(client):
    tea = "bank:520100216"
    assert page(client, changed="true")["total"] == 0
    client.patch(f"/api/transactions/{tea}", json={"category": "Groceries"})
    changed = page(client, changed="true")
    assert [t["id"] for t in changed["items"]] == [tea]
    assert changed["items"][0]["category"] == "Groceries"
    assert page(client, changed="false")["total"] == 803
    client.delete(f"/api/transactions/{tea}/category")
    assert page(client, changed="true")["total"] == 0


def test_cached_and_invalidated_by_a_correction(client):
    params = {"category": "Eating out", "month": "2025-12"}
    first = client.get("/api/transactions", params=params)
    again = client.get("/api/transactions", params=params, headers={"If-None-Match": first.headers["etag"]})
    assert again.status_code == 304
    client.patch("/api/transactions/bank:520100216", json={"category": "Groceries"})
    after = client.get("/api/transactions", params=params, headers={"If-None-Match": first.headers["etag"]})
    assert after.status_code == 200
    assert after.json()["total"] == first.json()["total"] - 1
    client.delete("/api/transactions/bank:520100216/category")


@pytest.mark.parametrize(
    "params",
    [
        {"sort": "raw"},
        {"sort": "amount; DROP TABLE transactions"},
        {"order": "sideways"},
        {"page": 0},
        {"page_size": 0},
        {"page_size": 201},
        {"category": "Not a category"},
        {"kind": "refund"},
        {"quality": "bad"},
        {"from": "2026-05", "to": "2026-01"},
        {"month": "2026-13"},
    ],
)
def test_bad_parameters_are_rejected(client, params):
    assert client.get("/api/transactions", params=params).status_code == 422
