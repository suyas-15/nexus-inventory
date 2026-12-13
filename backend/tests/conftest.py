import os

# Ye settings app import hone se PEHLE set honi chahiye
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production-0123456789"

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, SessionLocal, engine
from app.main import app
from app.models import Inventory, Product, Role, User, Warehouse
from app.security.password import hash_password


@pytest.fixture(autouse=True)
def fresh_db():
    """Har test ke liye nayi khaali database."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    roles = {n: Role(name=n) for n in ("admin", "employee", "customer")}
    db.add_all(roles.values())
    db.flush()
    db.add(User(name="Admin", email="admin@test.com",
                password_hash=hash_password("Admin12345"), role_id=roles["admin"].id))
    wh1 = Warehouse(name="Delhi", location="Delhi")
    wh2 = Warehouse(name="Bhopal", location="Bhopal")
    db.add_all([wh1, wh2])
    db.flush()
    laptop = Product(sku="LAP-001", name="Laptop", price=42000, tax_percent=18)
    db.add(laptop)
    db.flush()
    db.add(Inventory(product_id=laptop.id, warehouse_id=wh1.id, quantity=50))
    db.add(Inventory(product_id=laptop.id, warehouse_id=wh2.id, quantity=30))
    db.commit()
    db.close()
    yield


@pytest.fixture
def client():
    return TestClient(app)


def _login(client, email, password):
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture
def admin_h(client):
    return _login(client, "admin@test.com", "Admin12345")


@pytest.fixture
def make_customer(client):
    def _make(name="Rahul", email="rahul@test.com", password="Rahul1234"):
        r = client.post("/api/v1/auth/register", json={
            "name": name, "email": email,
            "password": password, "confirm_password": password})
        assert r.status_code == 201, r.text
        return _login(client, email, password)
    return _make


@pytest.fixture
def customer_h(make_customer):
    return make_customer()
