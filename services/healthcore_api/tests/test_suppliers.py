"""API tests for the supplier domain."""

import pytest
from fastapi.testclient import TestClient

from services.healthcore_api.database.suppliers import SupplierDatabase
from services.healthcore_api.main import app
from services.healthcore_api.dependencies import get_supplier_database
from services.healthcore_api.auth_dependencies import get_auth_database
from services.healthcore_api.database.auth import AuthDatabase
from services.healthcore_api.config import get_settings
from services.healthcore_api.database import seed as supplier_seed


@pytest.fixture
def client(tmp_path, monkeypatch):
      database = SupplierDatabase(db_path=tmp_path / "suppliers.json")
      auth_database = AuthDatabase(tmp_path / "auth.json")
      app.dependency_overrides[get_supplier_database] = lambda: database
      app.dependency_overrides[get_auth_database] = lambda: auth_database
      monkeypatch.setenv("SECRET_KEY", "supplier-test-secret-key-long-enough")
      get_settings.cache_clear()
      try:
            with TestClient(app) as test_client:
                  created = test_client.post("/users", json={"email": "supplier@example.com", "password": "a-secure-password"})
                  assert created.status_code == 201, created.text
                  login = test_client.post("/auth/login", json={"email": "supplier@example.com", "password": "a-secure-password"})
                  assert login.status_code == 200, login.text
                  test_client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
                  yield test_client
      finally:
            app.dependency_overrides.clear()
            database.close()
            auth_database.close()
            get_settings.cache_clear()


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
      valid_supplier(name="   "),
      valid_supplier(contract_renewal_date="   "),
      valid_supplier(contract_renewal_date="2025-02-30"),
      valid_supplier(contact_email="   "),
      valid_supplier(contact_email="not-an-email"),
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


def test_seed_database_closes_resource_when_seeding_fails(monkeypatch):
      class FailingDatabase:
            closed = False

            def supplier_exists_by_name_and_country(self, _name, _country):
                  raise RuntimeError("database read failed")

            def close(self):
                  self.closed = True

      database = FailingDatabase()
      monkeypatch.setattr(supplier_seed, "get_database", lambda: database)

      with pytest.raises(RuntimeError, match="database read failed"):
            supplier_seed.seed_database()

      assert database.closed is True


def test_supplier_list_filters_by_country_and_category(client):
      usa = client.post("/api/v1/suppliers", json=valid_supplier()).json()
      uk = client.post("/api/v1/suppliers", json=valid_supplier(
            name="Synthetic UK Partner", country="UK", currency="GBP", categories=["training_platforms"]
      )).json()

      assert [item["id"] for item in client.get("/api/v1/suppliers?country=USA").json()] == [usa["id"]]
      assert [item["id"] for item in client.get("/api/v1/suppliers?category=training_platforms").json()] == [usa["id"], uk["id"]]
      assert [item["id"] for item in client.get("/api/v1/suppliers?country=UK&category=training_platforms").json()] == [uk["id"]]


def test_supplier_unauthorized_and_missing_update_endpoints(client):
      authorized_headers = client.headers.pop("Authorization")
      try:
            assert client.get("/api/v1/suppliers").status_code == 401
            assert client.post("/api/v1/suppliers", json=valid_supplier()).status_code == 401
            assert client.patch("/api/v1/suppliers/999/rate", json={"monthly_rate": 10}).status_code == 401
      finally:
            client.headers["Authorization"] = authorized_headers

      assert client.get("/api/v1/suppliers/999").status_code == 404
      assert client.patch("/api/v1/suppliers/999/rate", json={"monthly_rate": 10}).status_code == 404
      assert client.patch("/api/v1/suppliers/999/status", json={"status": "active"}).status_code == 404
      assert client.delete("/api/v1/suppliers/999").status_code == 404
