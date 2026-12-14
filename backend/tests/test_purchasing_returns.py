from decimal import Decimal

from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models import Inventory

API = "/api/v1"


def total_stock():
    db = SessionLocal()
    try:
        return db.scalar(select(func.sum(Inventory.quantity)))
    finally:
        db.close()


def make_po(client, admin_h, qty=40):
    client.post(f"{API}/suppliers", headers=admin_h, json={"name": "Dell India"})
    r = client.post(f"{API}/purchase-orders", headers=admin_h, json={
        "supplier_id": 1, "warehouse_id": 1,
        "items": [{"product_id": 1, "quantity": qty, "unit_cost": 30000}]})
    assert r.status_code == 201, r.text
    return r.json()


def buy(client, customer_h, qty=2):
    r = client.post(f"{API}/bills", headers=customer_h,
                    json={"items": [{"product_id": 1, "quantity": qty}]})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def ret(client, admin_h, bill_id, qty):
    return client.post(f"{API}/returns", headers=admin_h, json={
        "bill_id": bill_id, "product_id": 1, "warehouse_id": 1,
        "quantity": qty, "reason": "damaged"})


def test_receive_po_adds_stock_once(client, admin_h):
    po = make_po(client, admin_h)
    assert po["status"] == "ordered"
    before = total_stock()
    r = client.post(f"{API}/purchase-orders/{po['id']}/receive", headers=admin_h)
    assert r.status_code == 200 and r.json()["status"] == "received"
    assert total_stock() == before + 40
    again = client.post(f"{API}/purchase-orders/{po['id']}/receive", headers=admin_h)
    assert again.status_code == 400
    assert total_stock() == before + 40        # double receive se stock nahi badha


def test_cancelled_po_cannot_be_received(client, admin_h):
    po = make_po(client, admin_h)
    assert client.post(f"{API}/purchase-orders/{po['id']}/cancel", headers=admin_h).status_code == 200
    before = total_stock()
    r = client.post(f"{API}/purchase-orders/{po['id']}/receive", headers=admin_h)
    assert r.status_code == 400
    assert total_stock() == before


def test_customer_cannot_manage_suppliers_or_returns(client, customer_h):
    assert client.post(f"{API}/suppliers", headers=customer_h, json={"name": "X Corp"}).status_code == 403
    assert client.get(f"{API}/purchase-orders", headers=customer_h).status_code == 403
    r = client.post(f"{API}/returns", headers=customer_h, json={
        "bill_id": 1, "product_id": 1, "warehouse_id": 1, "quantity": 1})
    assert r.status_code == 403


def test_return_restores_stock_and_refunds(client, admin_h, customer_h):
    bill_id = buy(client, customer_h, qty=2)        # total 94164.00
    after_sale = total_stock()
    r = ret(client, admin_h, bill_id, 1)
    assert r.status_code == 201, r.text
    assert Decimal(r.json()["refund_amount"]) == Decimal("47082.00")   # 94164 ka aadha
    assert total_stock() == after_sale + 1
    bill = client.get(f"{API}/bills/{bill_id}", headers=admin_h).json()
    assert bill["payment_status"] == "partially_refunded"

    assert ret(client, admin_h, bill_id, 1).status_code == 201
    bill = client.get(f"{API}/bills/{bill_id}", headers=admin_h).json()
    assert bill["payment_status"] == "refunded"


def test_cannot_return_more_than_bought(client, admin_h, customer_h):
    bill_id = buy(client, customer_h, qty=2)
    after_sale = total_stock()
    assert ret(client, admin_h, bill_id, 3).status_code == 400
    assert ret(client, admin_h, bill_id, 2).status_code == 201
    assert ret(client, admin_h, bill_id, 1).status_code == 400     # sab pehle hi lautaya ja chuka
    assert total_stock() == after_sale + 2


def test_return_for_unknown_bill_is_404(client, admin_h):
    assert ret(client, admin_h, 999, 1).status_code == 404


def test_dashboard_revenue_is_net_of_refunds(client, admin_h, customer_h):
    bill_id = buy(client, customer_h, qty=2)          # 94164.00
    assert ret(client, admin_h, bill_id, 1).status_code == 201   # 47082.00 wapas
    d = client.get(f"{API}/dashboard", headers=admin_h).json()
    assert Decimal(d["total_refunds"]) == Decimal("47082.00")
    assert Decimal(d["total_revenue"]) == Decimal("47082.00")
