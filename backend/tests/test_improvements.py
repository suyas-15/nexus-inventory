import pytest

from app.security import ratelimit

API = "/api/v1"


@pytest.fixture(autouse=True)
def clean_limiter():
    ratelimit.reset_all()
    yield
    ratelimit.reset_all()


def test_login_blocked_after_5_wrong_attempts(client):
    bad = {"email": "admin@test.com", "password": "galat12345"}
    for _ in range(5):
        assert client.post(f"{API}/auth/login", json=bad).status_code == 401
    assert client.post(f"{API}/auth/login", json=bad).status_code == 429
    # block hone ke baad sahi password bhi nahi chalta
    good = {"email": "admin@test.com", "password": "Admin12345"}
    assert client.post(f"{API}/auth/login", json=good).status_code == 429


def test_successful_login_resets_counter(client):
    bad = {"email": "admin@test.com", "password": "galat12345"}
    good = {"email": "admin@test.com", "password": "Admin12345"}
    for _ in range(4):
        client.post(f"{API}/auth/login", json=bad)
    assert client.post(f"{API}/auth/login", json=good).status_code == 200
    for _ in range(4):
        assert client.post(f"{API}/auth/login", json=bad).status_code == 401


def test_audit_logs_admin_only_and_records_bill(client, admin_h, customer_h):
    client.post(f"{API}/bills", headers=customer_h,
                json={"items": [{"product_id": 1, "quantity": 1}]})
    assert client.get(f"{API}/audit-logs", headers=customer_h).status_code == 403
    r = client.get(f"{API}/audit-logs", headers=admin_h)
    assert r.status_code == 200
    assert "create_bill" in [x["action"] for x in r.json()]
