"""API tests for the supplier domain."""

import pytest
from fastapi.testclient import TestClient

from services.healthcore_api.database.suppliers import SupplierDatabase
from services.healthcore_api.main import app
from services.healthcore_api.dependencies import get_supplier_database


@pytest.fixture
def client(tmp_path):
      database = SupplierDatabase(db_path=tmp_path / "suppliers.json")
      app.dependency_overrides[get_supplier_database] = lambda: database
      try:
            with TestClient(app) as test_client:
                  yield test_client
      finally:
            app.dependency_overrides.clear()
            database.close()


def valid_supplier(**overrides):
      payload = {
            "name": "Northstar Health",
            "country": "USA",
            "categories": ["clinical_software", "training_platforms"],
            "monthly_rate": 1250.0,
            "currency": "USD",
            "compliance_agreement": "BAA",
      }
      payload.update(overrides)
      return payload


def test_health_endpoint(client):
      response = client.get("/api/v1/health")
      assert response.status_code == 200
      assert response.json()["status"] == "healthy"


def test_supplier_crud_and_filtering(client):
      created = client.post("/api/v1/suppliers", json=valid_supplier())
      assert created.status_code == 201
      supplier = created.json()
      supplier_id = supplier["id"]
      assert supplier["categories"] == ["clinical_software", "training_platforms"]
      assert "updated_at" in supplier

      listed = client.get("/api/v1/suppliers?country=USA&category=clinical_software")
      assert listed.status_code == 200
      assert [item["id"] for item in listed.json()] == [supplier_id]

      fetched = client.get(f"/api/v1/suppliers/{supplier_id}")
      assert fetched.status_code == 200

      updated_rate = client.patch(
            f"/api/v1/suppliers/{supplier_id}/rate", json={"monthly_rate": 1800}
      )
      assert updated_rate.status_code == 200
      assert updated_rate.json()["monthly_rate"] == 1800

      updated_status = client.patch(
            f"/api/v1/suppliers/{supplier_id}/status", json={"status": "suspended"}
      )
      assert updated_status.status_code == 200
      assert updated_status.json()["status"] == "suspended"

      deleted = client.delete(f"/api/v1/suppliers/{supplier_id}")
      assert deleted.status_code == 204
      assert client.get(f"/api/v1/suppliers/{supplier_id}").status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        valid_supplier(monthly_rate=-1),
        valid_supplier(categories=[]),
        valid_supplier(country="USA", currency="GBP"),
        valid_supplier(categories=["not_a_category"]),
    ],
)
def test_invalid_supplier_payloads_are_rejected(client, payload):
    response = client.post("/api/v1/suppliers", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_missing_supplier_returns_404(client):
      response = client.get("/api/v1/suppliers/987654")
      assert response.status_code == 404
      assert response.json()["error"]["code"] == "NOT_FOUND"
      assert client.delete("/api/v1/suppliers/987654").status_code == 404
