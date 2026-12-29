"""A user's category correction is saved, counted, kept across reloads, and can be undone."""

import pytest
from fastapi.testclient import TestClient

import app.db as app_db
from app.config import Settings
from app.main import app

TEA = "bank:520100216"  # UPI-TEA POINT 80.00 on 08/12/2025 -> Eating out
SALARY = "bank:520100017"


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    from conftest import DATA_DIR

    tmp = tmp_path_factory.mktemp("corr")
    original = app_db.settings
    app_db.settings = Settings(data_dir=DATA_DIR, db_path=tmp / "corr.db", static_dir=tmp)
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app_db.settings = original


def dec(client):
    return client.get("/api/dashboard", params={"month": "2025-12"}).json()


def cat_total(d, name):
    return next((c["expenses"] for c in d["categories"] if c["category"] == name), 0)


def test_correction_is_saved_and_counted(client):
    before = dec(client)
    t = client.patch(f"/api/transactions/{TEA}", json={"category": "Groceries"}).json()
    assert t["category"] == "Groceries" and t["auto_category"] == "Eating out" and t["user_changed"]
    assert t["history"][-1] | {"changed_at": None} == {
        "action": "set", "old_category": "Eating out", "new_category": "Groceries", "changed_at": None}  # fmt: skip

    after = dec(client)
    assert cat_total(after, "Groceries") == cat_total(before, "Groceries") + 8000
    assert cat_total(after, "Eating out") == cat_total(before, "Eating out") - 8000
    assert after["totals"]["expenses"] == before["totals"]["expenses"]  # same group: total unchanged


def test_correction_survives_reload(client):
    run = client.post("/api/imports").json()
    assert run["stats"]["updated"] == 0  # the file did not change, and the correction is not in it
    assert client.get(f"/api/transactions/{TEA}").json()["category"] == "Groceries"


def test_moving_to_not_counted_leaves_the_totals(client):
    before = dec(client)
    client.patch(f"/api/transactions/{TEA}", json={"category": "Transfer"})
    after = dec(client)
    assert after["totals"]["expenses"] == before["totals"]["expenses"] - 8000
    assert client.get(f"/api/transactions/{TEA}").json()["kind"] == "transfer"


def test_correction_refreshes_cached_numbers(client):
    first = client.get("/api/dashboard")
    client.patch(f"/api/transactions/{TEA}", json={"category": "Shopping"})
    again = client.get("/api/dashboard", headers={"If-None-Match": first.headers["ETag"]})
    assert again.status_code == 200 and again.headers["ETag"] != first.headers["ETag"]


def test_choosing_the_automatic_category_again_removes_the_correction(client):
    t = client.patch(f"/api/transactions/{TEA}", json={"category": "Eating out"}).json()
    assert t["user_changed"] is False and t["history"][-1]["action"] == "reset"


def test_reset_endpoint(client):
    client.patch(f"/api/transactions/{TEA}", json={"category": "Groceries"})
    t = client.delete(f"/api/transactions/{TEA}/category").json()
    assert t["category"] == "Eating out" and not t["user_changed"]
    # resetting again changes nothing
    version = client.get("/api/meta").json()["data_version"]
    client.delete(f"/api/transactions/{TEA}/category")
    assert client.get("/api/meta").json()["data_version"] == version


def test_same_category_is_a_no_op(client):
    version = client.get("/api/meta").json()["data_version"]
    client.patch(f"/api/transactions/{TEA}", json={"category": "Eating out"})
    assert client.get("/api/meta").json()["data_version"] == version


@pytest.mark.parametrize(
    "txn_id, body, status",
    [
        (TEA, {"category": "Snacks"}, 422),  # not in the list
        (TEA, {"category": "Salary"}, 422),  # income category on money going out
        (TEA, {"category": ""}, 422),
        ("bank:nope", {"category": "Groceries"}, 404),
    ],
)
def test_bad_corrections_are_refused(client, txn_id, body, status):
    assert client.patch(f"/api/transactions/{txn_id}", json=body).status_code == status


def test_income_category_allowed_on_money_in(client):
    assert client.patch(f"/api/transactions/{SALARY}", json={"category": "Other income"}).status_code == 200
    client.delete(f"/api/transactions/{SALARY}/category")


def test_categories_endpoint(client):
    cats = client.get("/api/categories").json()
    assert [c["name"] for c in cats][:3] == ["Salary", "Interest", "Other income"]
    assert sum(c["count"] for c in cats) == 804
    assert next(c for c in cats if c["name"] == "Transfer")["group"] == "not_counted"


def test_transaction_detail_shows_source_values(client):
    t = client.get("/api/transactions/card:ctx_390e8573").json()  # Style Street refund
    assert t["kind"] == "expense" and t["amount"] == 371400
    assert t["source_kind"] == "refund" and t["original_label"] == "SHOPPING"
    assert t["posted_at"] == "2026-11-27T15:37:00+05:30" and t["raw"]["amount_minor"] == -371400
