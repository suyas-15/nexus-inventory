from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models import Bill, Inventory, StockMovement

API = "/api/v1"


def total_stock():
    db = SessionLocal()
    try:
        return db.scalar(select(func.sum(Inventory.quantity)))
    finally:
        db.close()


def test_signup_duplicate_email(client):
    body = {"name": "Rahul", "email": "r@test.com",
            "password": "Rahul1234", "confirm_password": "Rahul1234"}
    assert client.post(f"{API}/auth/register", json=body).status_code == 201
    assert client.post(f"{API}/auth/register", json=body).status_code == 409


def test_wrong_password_rejected(client):
    r = client.post(f"{API}/auth/login",
                    json={"email": "admin@test.com", "password": "galat12345"})
    assert r.status_code == 401


def test_customer_cannot_use_admin_api(client, customer_h):
    r = client.post(f"{API}/products", headers=customer_h,
                    json={"sku": "X-1", "name": "Mouse", "price": 500})
    assert r.status_code == 403


def test_missing_token_is_401(client):
    assert client.get(f"{API}/products").status_code == 401


def test_purchase_deducts_stock_and_writes_ledger(client, customer_h):
    before = total_stock()
    r = client.post(f"{API}/bills", headers=customer_h,
                    json={"items": [{"product_id": 1, "quantity": 2}], "payment_method": "upi"})
    assert r.status_code == 201, r.text
    bill = r.json()
    assert bill["subtotal"] == "84000.00"
    assert bill["discount_amount"] == "4200.00"
    assert bill["tax_amount"] == "14364.00"
    assert bill["total"] == "94164.00"
    assert total_stock() == before - 2
    db = SessionLocal()
    sales = db.scalars(select(StockMovement).where(StockMovement.movement_type == "sale")).all()
    db.close()
    assert sum(m.change for m in sales) == -2


def test_insufficient_stock_rolls_back(client, customer_h):
    before = total_stock()
    r = client.post(f"{API}/bills", headers=customer_h,
                    json={"items": [{"product_id": 1, "quantity": 500}]})
    assert r.status_code == 400
    assert total_stock() == before          # stock nahi badla
    db = SessionLocal()
    assert db.scalar(select(func.count()).select_from(Bill)) == 0   # aadha bill nahi bacha
    db.close()


def test_price_snapshot_survives_price_change(client, customer_h, admin_h):
    client.post(f"{API}/bills", headers=customer_h,
                json={"items": [{"product_id": 1, "quantity": 1}]})
    r = client.put(f"{API}/products/1", headers=admin_h, json={"price": 50000})
    assert r.status_code == 200
    bills = client.get(f"{API}/bills", headers=customer_h).json()
    assert bills[0]["items"][0]["unit_price"] == "42000.00"


def test_customer_cannot_see_other_customers_bill(client, customer_h, make_customer):
    bill_id = client.post(f"{API}/bills", headers=customer_h,
                          json={"items": [{"product_id": 1, "quantity": 1}]}).json()["id"]
    other = make_customer("Amit", "amit@test.com", "Amit12345")
    assert client.get(f"{API}/bills/{bill_id}", headers=other).status_code == 404
    assert client.get(f"{API}/bills/{bill_id}/receipt", headers=other).status_code == 404


def test_transfer_moves_stock_and_failed_transfer_changes_nothing(client, admin_h):
    ok = client.post(f"{API}/stock/transfer", headers=admin_h, json={
        "product_id": 1, "from_warehouse_id": 1, "to_warehouse_id": 2, "quantity": 20})
    assert ok.status_code == 200
    inv = {r["warehouse_id"]: r["quantity"] for r in client.get(f"{API}/inventory", headers=admin_h).json()}
    assert inv == {1: 30, 2: 50}
    bad = client.post(f"{API}/stock/transfer", headers=admin_h, json={
        "product_id": 1, "from_warehouse_id": 1, "to_warehouse_id": 2, "quantity": 999})
    assert bad.status_code == 400
    inv = {r["warehouse_id"]: r["quantity"] for r in client.get(f"{API}/inventory", headers=admin_h).json()}
    assert inv == {1: 30, 2: 50}
