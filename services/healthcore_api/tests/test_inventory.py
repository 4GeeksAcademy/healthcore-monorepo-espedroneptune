"""Synthetic SQLite API tests for authenticated inventory workflows."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func
from sqlmodel import SQLModel, create_engine, select

from services.healthcore_api.auth_dependencies import get_auth_database
from services.healthcore_api.config import get_settings
from services.healthcore_api.database.auth import AuthDatabase
from services.healthcore_api.database.inventory import get_engine, get_session
from services.healthcore_api.main import app
from services.healthcore_api.models.inventory import MedicalSupply, SupplyConsumption, SupplyDelivery
from sqlmodel import Session


@pytest.fixture

def inventory_client(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "inventory-test-secret-key-long-enough")
    get_settings.cache_clear()
    get_engine.cache_clear()
    sqlite_engine = create_engine(f"sqlite:///{tmp_path / 'inventory.sqlite'}")
    SQLModel.metadata.create_all(sqlite_engine)
    auth_database = AuthDatabase(tmp_path / "auth.json")
    app.dependency_overrides[get_auth_database] = lambda: auth_database

    def session_override():
        with Session(sqlite_engine) as session:
            yield session

    app.dependency_overrides[get_session] = session_override
    try:
        with TestClient(app) as client:
            created = client.post("/users", json={"email": "stock@example.com", "password": "secure-test-password"})
            assert created.status_code == 201, created.text
            token = client.post(
                "/auth/login", json={"email": "stock@example.com", "password": "secure-test-password"}
            ).json()["access_token"]
            client.headers["Authorization"] = f"Bearer {token}"
            yield client, sqlite_engine, auth_database
    finally:
        app.dependency_overrides.clear()
        auth_database.close()
        sqlite_engine.dispose()
        get_engine.cache_clear()
        get_settings.cache_clear()


def test_all_six_inventory_endpoints_and_computed_stock(inventory_client):
    client, engine, auth_database = inventory_client
    assert client.get("/inventory/products").json() == []
    assert client.get("/inventory/orders").json() == {"deliveries": [], "consumptions": []}

    created = client.post("/inventory/products", json={
        "name": "Test gloves", "sku": "TEST-PPE-001", "category": "ppe", "unit": "box", "country": "US",
    })
    assert created.status_code == 201, created.text
    supply = created.json()
    supply_id = supply["id"]
    assert supply["country"] == "US"
    assert supply["current_stock"] == 0
    assert client.get(f"/inventory/products/{supply_id}").json()["current_stock"] == 0

    for quantity, vendor, clinic in ((40, "Synthetic Vendor A", 1), (20, "Synthetic Vendor B", 10)):
        response = client.post("/inventory/orders/inbound", json={
            "supply_id": supply_id, "quantity": quantity, "vendor_name": vendor, "clinic_id": clinic,
        })
        assert response.status_code == 201, response.text
        assert response.json()["user_uuid"] == auth_database.get_user_by_id(1)["uuid"]
        assert response.json()["supply"]["country"] == "US"

    for quantity, event in ((5, "clinical_use"), (3, "expiry_waste")):
        response = client.post("/inventory/orders/outbound", json={
            "supply_id": supply_id, "quantity": quantity, "consumption_type": event, "clinic_id": 1,
        })
        assert response.status_code == 201, response.text
        assert response.json()["consumption_type"] == event

    assert client.get("/inventory/products").json()[0]["current_stock"] == 52
    assert client.get(f"/inventory/products/{supply_id}").json()["current_stock"] == 52
    orders = client.get("/inventory/orders").json()
    assert len(orders["deliveries"]) == 2
    assert len(orders["consumptions"]) == 2
    with Session(engine) as session:
        assert session.exec(select(func.count()).select_from(MedicalSupply)).one() == 1
        assert session.exec(select(func.count()).select_from(SupplyDelivery)).one() == 2
        assert session.exec(select(func.count()).select_from(SupplyConsumption)).one() == 2
        assert "current_stock" not in MedicalSupply.__table__.columns


def test_insufficient_stock_is_rejected_before_write(inventory_client):
    client, engine, _ = inventory_client
    supply = client.post("/inventory/products", json={
        "name": "Limited supply", "sku": "TEST-LIMITED-001", "category": "consumables", "unit": "unit", "country": "UK",
    }).json()
    too_much = client.post("/inventory/orders/outbound", json={
        "supply_id": supply["id"], "quantity": 1, "consumption_type": "clinical_use", "clinic_id": 12,
    })
    assert too_much.status_code == 400
    assert too_much.json()["error"]["message"] == "Insufficient stock for supply 'Limited supply'. Available: 0, requested: 1."
    with Session(engine) as session:
        assert session.exec(select(func.count()).select_from(SupplyConsumption)).one() == 0


def test_inventory_validation_and_not_found(inventory_client):
    client, _, _ = inventory_client
    invalid_product = client.post("/inventory/products", json={
        "name": "Bad country", "sku": "TEST-BAD-COUNTRY", "category": "ppe", "unit": "box", "country": "CA",
    })
    assert invalid_product.status_code == 422
    invalid_category = client.post("/inventory/products", json={
        "name": "Bad category", "sku": "TEST-BAD-CATEGORY", "category": "other", "unit": "box", "country": "US",
    })
    assert invalid_category.status_code == 422
    assert client.get("/inventory/products/99999").status_code == 404
    assert client.post("/inventory/orders/inbound", json={
        "supply_id": 99999, "quantity": 1, "vendor_name": "Test vendor", "clinic_id": 1,
    }).status_code == 404

    product = client.post("/inventory/products", json={
        "name": "Validation supply", "sku": "TEST-VALIDATION-001", "category": "diagnostics", "unit": "unit", "country": "US",
    }).json()
    invalid_type = client.post("/inventory/orders/outbound", json={
        "supply_id": product["id"], "quantity": 1, "consumption_type": "discarded", "clinic_id": 1,
    })
    assert invalid_type.status_code == 422
    assert client.post("/inventory/orders/inbound", json={
        "supply_id": product["id"], "quantity": 0, "vendor_name": "Test vendor", "clinic_id": 1,
    }).status_code == 422
    assert client.post("/inventory/orders/inbound", json={
        "supply_id": product["id"], "quantity": 1, "vendor_name": "Test vendor", "clinic_id": 13,
    }).status_code == 422


def test_every_inventory_route_requires_existing_auth_dependency(inventory_client):
    client, _, _ = inventory_client
    authorized = client.headers.pop("Authorization")
    try:
        assert client.get("/inventory/products").status_code == 401
        assert client.post("/inventory/products", json={}).status_code == 401
        assert client.get("/inventory/products/1").status_code == 401
        assert client.post("/inventory/orders/inbound", json={}).status_code == 401
        assert client.post("/inventory/orders/outbound", json={}).status_code == 401
        assert client.get("/inventory/orders").status_code == 401
    finally:
        client.headers["Authorization"] = authorized
