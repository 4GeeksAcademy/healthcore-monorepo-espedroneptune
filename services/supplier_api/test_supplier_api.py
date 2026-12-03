"""
Comprehensive test suite for the Supplier Management System API.

Tests cover:
- API endpoints (POST, GET, PATCH, DELETE)
- Pydantic validation
- Database operations
- Filter functionality
- Error handling
"""

import pytest
import json
import os
from pathlib import Path
from fastapi.testclient import TestClient
from app import app
from database import SupplierDatabase
from models import SupplierCreate, SupplierStatus, Category, Country, Currency


# Use a test database file
TEST_DB_PATH = "test_db.json"


@pytest.fixture(autouse=True)
def cleanup_test_db():
    """Clean up test database before and after each test."""
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)
    yield
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def test_db():
    """Create a test database instance."""
    db = SupplierDatabase(db_path=TEST_DB_PATH)
    return db


class TestHealthEndpoint:
    """Test the health check endpoint."""
    
    def test_health_check(self, client):
        """Test that health endpoint returns healthy status."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}


class TestSupplierCreation:
    """Test supplier creation endpoint."""
    
    def test_create_supplier_success(self, client):
        """Test creating a valid supplier."""
        supplier_data = {
            "name": "Test Healthcare Solutions",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000.00,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Healthcare Solutions"
        assert data["country"] == "USA"
        assert data["monthly_rate"] == 5000.00
        assert "id" in data
        assert data["status"] == "active"
        assert "created_at" in data
        assert "updated_at" in data

    def test_create_supplier_missing_field(self, client):
        """Test creating supplier with missing required field."""
        supplier_data = {
            "name": "Test Healthcare Solutions",
            "country": "USA",
            # Missing category
            "monthly_rate": 5000.00,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 422
        assert "category" in str(response.json())

    def test_create_supplier_negative_rate(self, client):
        """Test that negative rate is rejected."""
        supplier_data = {
            "name": "Test Healthcare Solutions",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": -1000.00,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 422
        assert "rate" in str(response.json()).lower()

    def test_create_supplier_zero_rate(self, client):
        """Test that zero rate is rejected."""
        supplier_data = {
            "name": "Test Healthcare Solutions",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 0,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 422

    def test_create_supplier_country_currency_mismatch_usa(self, client):
        """Test that USA country requires USD currency."""
        supplier_data = {
            "name": "Test Healthcare Solutions",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000.00,
            "currency": "GBP",  # Wrong currency for USA
            "compliance_agreement": "BAA"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 422
        assert "currency" in str(response.json()).lower()

    def test_create_supplier_country_currency_mismatch_uk(self, client):
        """Test that UK country requires GBP currency."""
        supplier_data = {
            "name": "Test Healthcare Solutions",
            "country": "UK",
            "category": "clinical_software",
            "monthly_rate": 5000.00,
            "currency": "USD",  # Wrong currency for UK
            "compliance_agreement": "BAA"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 422

    def test_create_supplier_invalid_category(self, client):
        """Test that invalid category is rejected."""
        supplier_data = {
            "name": "Test Healthcare Solutions",
            "country": "USA",
            "category": "invalid_category",
            "monthly_rate": 5000.00,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 422

    def test_create_supplier_invalid_compliance(self, client):
        """Test that invalid compliance agreement is rejected."""
        supplier_data = {
            "name": "Test Healthcare Solutions",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000.00,
            "currency": "USD",
            "compliance_agreement": "INVALID"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 422

    def test_create_multiple_suppliers(self, client):
        """Test creating multiple suppliers."""
        suppliers = [
            {
                "name": "Supplier 1",
                "country": "USA",
                "category": "clinical_software",
                "monthly_rate": 1000,
                "currency": "USD",
                "compliance_agreement": "BAA"
            },
            {
                "name": "Supplier 2",
                "country": "UK",
                "category": "analytics",
                "monthly_rate": 2000,
                "currency": "GBP",
                "compliance_agreement": "DPA"
            }
        ]
        
        for supplier in suppliers:
            response = client.post("/suppliers", json=supplier)
            assert response.status_code == 201


class TestSupplierRetrieval:
    """Test supplier retrieval endpoints."""
    
    def test_get_suppliers_empty(self, client):
        """Test getting suppliers when database is empty."""
        response = client.get("/suppliers")
        assert response.status_code == 200
        assert response.json() == []

    def test_get_suppliers_with_data(self, client):
        """Test getting suppliers when data exists."""
        # Create a supplier
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        create_response = client.post("/suppliers", json=supplier_data)
        assert create_response.status_code == 201
        
        # Get all suppliers
        response = client.get("/suppliers")
        assert response.status_code == 200
        suppliers = response.json()
        assert len(suppliers) == 1
        assert suppliers[0]["name"] == "Test Supplier"

    def test_get_supplier_by_id(self, client):
        """Test getting a specific supplier by ID."""
        # Create a supplier
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        create_response = client.post("/suppliers", json=supplier_data)
        supplier_id = create_response.json()["id"]
        
        # Get by ID
        response = client.get(f"/suppliers/{supplier_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == supplier_id
        assert data["name"] == "Test Supplier"

    def test_get_supplier_by_invalid_id(self, client):
        """Test getting supplier with invalid ID."""
        response = client.get("/suppliers/99999")
        assert response.status_code == 404

    def test_filter_by_country_usa(self, client):
        """Test filtering suppliers by USA country."""
        # Create USA supplier
        usa_supplier = {
            "name": "USA Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        client.post("/suppliers", json=usa_supplier)
        
        # Create UK supplier
        uk_supplier = {
            "name": "UK Supplier",
            "country": "UK",
            "category": "analytics",
            "monthly_rate": 3000,
            "currency": "GBP",
            "compliance_agreement": "DPA"
        }
        client.post("/suppliers", json=uk_supplier)
        
        # Filter by USA
        response = client.get("/suppliers?country=USA")
        assert response.status_code == 200
        suppliers = response.json()
        assert len(suppliers) == 1
        assert suppliers[0]["country"] == "USA"

    def test_filter_by_country_uk(self, client):
        """Test filtering suppliers by UK country."""
        # Create USA supplier
        usa_supplier = {
            "name": "USA Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        client.post("/suppliers", json=usa_supplier)
        
        # Create UK supplier
        uk_supplier = {
            "name": "UK Supplier",
            "country": "UK",
            "category": "analytics",
            "monthly_rate": 3000,
            "currency": "GBP",
            "compliance_agreement": "DPA"
        }
        client.post("/suppliers", json=uk_supplier)
        
        # Filter by UK
        response = client.get("/suppliers?country=UK")
        assert response.status_code == 200
        suppliers = response.json()
        assert len(suppliers) == 1
        assert suppliers[0]["country"] == "UK"

    def test_filter_by_category(self, client):
        """Test filtering suppliers by category."""
        # Create suppliers with different categories
        supplier1 = {
            "name": "Clinical Software Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        client.post("/suppliers", json=supplier1)
        
        supplier2 = {
            "name": "Analytics Supplier",
            "country": "USA",
            "category": "analytics",
            "monthly_rate": 3000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        client.post("/suppliers", json=supplier2)
        
        # Filter by clinical_software
        response = client.get("/suppliers?category=clinical_software")
        assert response.status_code == 200
        suppliers = response.json()
        assert len(suppliers) == 1
        assert suppliers[0]["category"] == "clinical_software"

    def test_filter_by_multiple_params(self, client):
        """Test filtering by multiple parameters."""
        # Create suppliers
        supplier1 = {
            "name": "USA Clinical Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        client.post("/suppliers", json=supplier1)
        
        supplier2 = {
            "name": "USA Analytics Supplier",
            "country": "USA",
            "category": "analytics",
            "monthly_rate": 3000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        client.post("/suppliers", json=supplier2)
        
        supplier3 = {
            "name": "UK Clinical Supplier",
            "country": "UK",
            "category": "clinical_software",
            "monthly_rate": 4000,
            "currency": "GBP",
            "compliance_agreement": "DPA"
        }
        client.post("/suppliers", json=supplier3)
        
        # Filter by USA and clinical_software
        response = client.get("/suppliers?country=USA&category=clinical_software")
        assert response.status_code == 200
        suppliers = response.json()
        assert len(suppliers) == 1
        assert suppliers[0]["country"] == "USA"
        assert suppliers[0]["category"] == "clinical_software"


class TestSupplierUpdate:
    """Test supplier update endpoints."""
    
    def test_update_rate(self, client):
        """Test updating supplier rate."""
        # Create a supplier
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        create_response = client.post("/suppliers", json=supplier_data)
        supplier_id = create_response.json()["id"]
        original_updated_at = create_response.json()["updated_at"]
        
        # Update rate
        import time
        time.sleep(0.1)  # Small delay to ensure timestamp difference
        
        update_data = {"monthly_rate": 7500}
        response = client.patch(f"/suppliers/{supplier_id}/rate", json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data["monthly_rate"] == 7500
        assert data["updated_at"] != original_updated_at  # Timestamp should change

    def test_update_rate_negative(self, client):
        """Test that negative rate is rejected in update."""
        # Create a supplier
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        create_response = client.post("/suppliers", json=supplier_data)
        supplier_id = create_response.json()["id"]
        
        # Try to update with negative rate
        update_data = {"monthly_rate": -1000}
        response = client.patch(f"/suppliers/{supplier_id}/rate", json=update_data)
        assert response.status_code == 422

    def test_update_rate_zero(self, client):
        """Test that zero rate is rejected in update."""
        # Create a supplier
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        create_response = client.post("/suppliers", json=supplier_data)
        supplier_id = create_response.json()["id"]
        
        # Try to update with zero rate
        update_data = {"monthly_rate": 0}
        response = client.patch(f"/suppliers/{supplier_id}/rate", json=update_data)
        assert response.status_code == 422

    def test_update_status_to_suspended(self, client):
        """Test updating supplier status to suspended."""
        # Create a supplier
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        create_response = client.post("/suppliers", json=supplier_data)
        supplier_id = create_response.json()["id"]
        
        # Update status to suspended
        update_data = {"status": "suspended"}
        response = client.patch(f"/suppliers/{supplier_id}/status", json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "suspended"

    def test_update_status_to_active(self, client):
        """Test updating supplier status to active."""
        # Create a supplier
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        create_response = client.post("/suppliers", json=supplier_data)
        supplier_id = create_response.json()["id"]
        
        # First suspend
        client.patch(f"/suppliers/{supplier_id}/status", json={"status": "suspended"})
        
        # Then activate
        update_data = {"status": "active"}
        response = client.patch(f"/suppliers/{supplier_id}/status", json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "active"

    def test_update_status_invalid(self, client):
        """Test that invalid status is rejected."""
        # Create a supplier
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        create_response = client.post("/suppliers", json=supplier_data)
        supplier_id = create_response.json()["id"]
        
        # Try to update with invalid status
        update_data = {"status": "invalid_status"}
        response = client.patch(f"/suppliers/{supplier_id}/status", json=update_data)
        assert response.status_code == 422

    def test_update_nonexistent_supplier(self, client):
        """Test updating a supplier that doesn't exist."""
        update_data = {"monthly_rate": 7500}
        response = client.patch("/suppliers/99999/rate", json=update_data)
        assert response.status_code == 404


class TestSupplierDeletion:
    """Test supplier deletion endpoint."""
    
    def test_delete_supplier(self, client):
        """Test deleting a supplier."""
        # Create a supplier
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        create_response = client.post("/suppliers", json=supplier_data)
        supplier_id = create_response.json()["id"]
        
        # Delete the supplier
        response = client.delete(f"/suppliers/{supplier_id}")
        assert response.status_code == 200
        
        # Verify it's gone
        response = client.get(f"/suppliers/{supplier_id}")
        assert response.status_code == 404

    def test_delete_nonexistent_supplier(self, client):
        """Test deleting a supplier that doesn't exist."""
        response = client.delete("/suppliers/99999")
        assert response.status_code == 404

    def test_delete_multiple_suppliers(self, client):
        """Test deleting multiple suppliers."""
        # Create multiple suppliers
        ids = []
        for i in range(3):
            supplier_data = {
                "name": f"Test Supplier {i}",
                "country": "USA",
                "category": "clinical_software",
                "monthly_rate": 5000 + (i * 100),
                "currency": "USD",
                "compliance_agreement": "BAA"
            }
            response = client.post("/suppliers", json=supplier_data)
            ids.append(response.json()["id"])
        
        # Verify 3 suppliers exist
        response = client.get("/suppliers")
        assert len(response.json()) == 3
        
        # Delete all suppliers
        for supplier_id in ids:
            response = client.delete(f"/suppliers/{supplier_id}")
            assert response.status_code == 200
        
        # Verify all deleted
        response = client.get("/suppliers")
        assert len(response.json()) == 0


class TestDataValidation:
    """Test Pydantic model validation."""
    
    def test_all_valid_categories(self, client):
        """Test that all valid categories are accepted."""
        valid_categories = [
            "clinical_software", "consulting", "data_analytics",
            "infrastructure", "managed_services", "pharmacy",
            "staffing", "supply_chain", "telecommunications", "managed_it"
        ]
        
        for category in valid_categories:
            supplier_data = {
                "name": f"Supplier for {category}",
                "country": "USA",
                "category": category,
                "monthly_rate": 5000,
                "currency": "USD",
                "compliance_agreement": "BAA"
            }
            response = client.post("/suppliers", json=supplier_data)
            assert response.status_code == 201, f"Failed for category: {category}"

    def test_all_valid_compliance_agreements(self, client):
        """Test that all valid compliance agreements are accepted."""
        valid_agreements = ["BAA", "DPA", "BAA and DPA"]
        
        for agreement in valid_agreements:
            supplier_data = {
                "name": f"Supplier for {agreement}",
                "country": "USA",
                "category": "clinical_software",
                "monthly_rate": 5000,
                "currency": "USD",
                "compliance_agreement": agreement
            }
            response = client.post("/suppliers", json=supplier_data)
            assert response.status_code == 201, f"Failed for agreement: {agreement}"

    def test_rate_decimal_precision(self, client):
        """Test that rate handles decimal precision."""
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 1234.56,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 201
        assert response.json()["monthly_rate"] == 1234.56

    def test_very_large_rate(self, client):
        """Test that very large rates are accepted."""
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 999999999.99,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 201
        assert response.json()["monthly_rate"] == 999999999.99

    def test_minimum_valid_rate(self, client):
        """Test that very small positive rates are accepted."""
        supplier_data = {
            "name": "Test Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 0.01,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 201
        assert response.json()["monthly_rate"] == 0.01


class TestDatabasePersistence:
    """Test database persistence using the test database."""
    
    def test_data_persists_between_operations(self, test_db):
        """Test that data persists in the database."""
        # Insert data
        supplier = {
            "name": "Persistent Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA",
            "status": "active"
        }
        supplier_id = test_db.insert(supplier)
        assert supplier_id is not None
        
        # Retrieve and verify
        retrieved = test_db.get_by_id(supplier_id)
        assert retrieved is not None
        assert retrieved["name"] == "Persistent Supplier"
        
        # Update and verify
        test_db.update_rate(supplier_id, 7500)
        updated = test_db.get_by_id(supplier_id)
        assert updated["monthly_rate"] == 7500

    def test_idempotent_supplier_check(self, test_db):
        """Test idempotent check for duplicate suppliers."""
        supplier = {
            "name": "Unique Supplier",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA",
            "status": "active"
        }
        
        # Insert first time
        test_db.insert(supplier)
        
        # Check if exists
        exists = test_db.supplier_exists_by_name_and_country("Unique Supplier", "USA")
        assert exists is True
        
        # Different country should not exist
        exists = test_db.supplier_exists_by_name_and_country("Unique Supplier", "UK")
        assert exists is False


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
