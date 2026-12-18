import os
import json
import hmac
import hashlib

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main import app
from database import Base, get_db

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    bind=TEST_ENGINE,
    autoflush=False,
    autocommit=False
)

API_KEY = os.getenv("API_KEY", "task4_secure_api_key_2026")
WEBHOOK_SECRET = os.getenv(
    "WEBHOOK_SECRET",
    "task4_webhook_secret_2026"
)


@pytest.fixture
def client():
    Base.metadata.create_all(bind=TEST_ENGINE)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=TEST_ENGINE)


def auth_headers():
    return {"X-API-Key": API_KEY}


def create_customer(client, name="Arun", email="arun@example.com"):
    return client.post(
        "/customers",
        json={"name": name, "email": email},
        headers=auth_headers()
    )


def test_customer_crud_and_pagination(client):
    response = create_customer(client)
    assert response.status_code == 201

    customer_id = response.json()["id"]

    for number in range(2, 7):
        result = create_customer(
            client,
            f"Customer {number}",
            f"customer{number}@example.com"
        )
        assert result.status_code == 201

    response = client.get(
        "/customers?page=1&per_page=5",
        headers=auth_headers()
    )
    assert response.status_code == 200
    assert len(response.json()["customers"]) == 5

    response = client.get(
        f"/customers/{customer_id}",
        headers=auth_headers()
    )
    assert response.status_code == 200

    response = client.put(
        f"/customers/{customer_id}",
        json={
            "name": "Arun Updated",
            "email": "arunupdated@example.com"
        },
        headers=auth_headers()
    )
    assert response.status_code == 200

    response = client.delete(
        f"/customers/{customer_id}",
        headers=auth_headers()
    )
    assert response.status_code == 200


def test_missing_api_key(client):
    response = client.get("/customers")
    assert response.status_code == 401


def test_wrong_api_key(client):
    response = client.get(
        "/customers",
        headers={"X-API-Key": "wrong-key"}
    )
    assert response.status_code == 403


def test_customer_not_found(client):
    response = client.get(
        "/customers/99999",
        headers=auth_headers()
    )
    assert response.status_code == 404


def test_duplicate_customer(client):
    create_customer(client)

    response = create_customer(client)
    assert response.status_code == 409


def test_invalid_customer_data(client):
    response = client.post(
        "/customers",
        json={"name": "Test", "email": "invalid-email"},
        headers=auth_headers()
    )
    assert response.status_code == 422


def test_valid_webhook(client):
    body = json.dumps({
        "event": "order.created",
        "customer_id": 1,
        "amount": 1300
    }).encode()

    signature = hmac.new(
        WEBHOOK_SECRET.encode(),
        body,
        hashlib.sha256
    ).hexdigest()

    response = client.post(
        "/webhooks/order-events",
        content=body,
        headers={"X-Signature": signature}
    )
    assert response.status_code == 200


def test_tampered_webhook(client):
    body = json.dumps({
        "event": "order.created",
        "customer_id": 1,
        "amount": 1300
    }).encode()

    response = client.post(
        "/webhooks/order-events",
        content=body,
        headers={"X-Signature": "invalid-signature"}
    )
    assert response.status_code == 401