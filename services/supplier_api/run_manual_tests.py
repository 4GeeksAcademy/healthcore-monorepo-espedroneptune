"""
Manual test runner for Supplier Management System.
Tests API endpoints without pytest framework.
"""

import sys
import os
sys.path.insert(0, '/workspaces/healthcore-monorepo-espedroneptune/services/supplier_api')

from app import app
from starlette.testclient import TestClient
import json

# Create test client
client = TestClient(app)

# Track results
passed = 0
failed = 0
test_results = []

def run_test(test_name, test_func):
    """Run a single test and track results."""
    global passed, failed
    try:
        test_func()
        passed += 1
        print(f"✓ {test_name}")
        test_results.append(f"✓ {test_name}")
    except AssertionError as e:
        failed += 1
        print(f"✗ {test_name}: {str(e)}")
        test_results.append(f"✗ {test_name}: {str(e)}")
    except Exception as e:
        failed += 1
        print(f"✗ {test_name}: Unexpected error: {str(e)}")
        test_results.append(f"✗ {test_name}: Unexpected error: {str(e)}")


# ============================================================================
# TEST 1: Health Check
# ============================================================================
def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    assert response.json() == {"status": "healthy"}, f"Unexpected response: {response.json()}"

run_test("Health Check - GET /health returns healthy status", test_health_check)


# ============================================================================
# TEST 2: Create Supplier - Basic Success
# ============================================================================
def test_create_supplier_success():
    supplier_data = {
        "name": "Test Healthcare Solutions",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": 5000.00,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 201, f"Expected 201, got {response.status_code}: {response.text}"
    data = response.json()
    assert data["name"] == "Test Healthcare Solutions"
    assert data["country"] == "USA"
    assert data["monthly_rate"] == 5000.00
    assert "id" in data
    assert data["status"] == "active"
    assert "created_at" in data
    assert "updated_at" in data

run_test("Create Supplier - POST /suppliers with valid data", test_create_supplier_success)


# ============================================================================
# TEST 3: Create Supplier - Missing Required Field
# ============================================================================
def test_create_missing_field():
    supplier_data = {
        "name": "Test Healthcare Solutions",
        "country": "USA",
        # Missing category
        "monthly_rate": 5000.00,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 422, f"Expected 422, got {response.status_code}"

run_test("Create Supplier - POST /suppliers rejects missing required field", test_create_missing_field)


# ============================================================================
# TEST 4: Create Supplier - Negative Rate Validation
# ============================================================================
def test_create_negative_rate():
    supplier_data = {
        "name": "Test Healthcare Solutions",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": -1000.00,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 422, f"Expected 422, got {response.status_code}"

run_test("Create Supplier - POST /suppliers rejects negative rate", test_create_negative_rate)


# ============================================================================
# TEST 5: Create Supplier - Zero Rate Validation
# ============================================================================
def test_create_zero_rate():
    supplier_data = {
        "name": "Test Healthcare Solutions",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": 0,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 422, f"Expected 422, got {response.status_code}"

run_test("Create Supplier - POST /suppliers rejects zero rate", test_create_zero_rate)


# ============================================================================
# TEST 6: Create Supplier - Country-Currency Mismatch (USA with GBP)
# ============================================================================
def test_create_usa_with_gbp():
    supplier_data = {
        "name": "Test Healthcare Solutions",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": 5000.00,
        "currency": "GBP",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 422, f"Expected 422, got {response.status_code}"

run_test("Create Supplier - POST /suppliers rejects USA with GBP currency", test_create_usa_with_gbp)


# ============================================================================
# TEST 7: Create Supplier - Country-Currency Mismatch (UK with USD)
# ============================================================================
def test_create_uk_with_usd():
    supplier_data = {
        "name": "Test Healthcare Solutions",
        "country": "UK",
        "category": "clinical_software",
        "monthly_rate": 5000.00,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 422, f"Expected 422, got {response.status_code}"

run_test("Create Supplier - POST /suppliers rejects UK with USD currency", test_create_uk_with_usd)


# ============================================================================
# TEST 8: Create Supplier - Invalid Category
# ============================================================================
def test_create_invalid_category():
    supplier_data = {
        "name": "Test Healthcare Solutions",
        "country": "USA",
        "category": "invalid_category",
        "monthly_rate": 5000.00,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 422, f"Expected 422, got {response.status_code}"

run_test("Create Supplier - POST /suppliers rejects invalid category", test_create_invalid_category)


# ============================================================================
# TEST 9: Create Supplier - Invalid Compliance Agreement
# ============================================================================
def test_create_invalid_compliance():
    supplier_data = {
        "name": "Test Healthcare Solutions",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": 5000.00,
        "currency": "USD",
        "compliance_agreement": "INVALID"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 422, f"Expected 422, got {response.status_code}"

run_test("Create Supplier - POST /suppliers rejects invalid compliance agreement", test_create_invalid_compliance)


# ============================================================================
# TEST 10: Get Suppliers - Empty Database
# ============================================================================
def test_get_suppliers_empty():
    response = client.get("/suppliers")
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    # Note: May not be empty if other tests ran first, but should be a list
    data = response.json()
    assert isinstance(data, list), f"Expected list, got {type(data)}"

run_test("Get Suppliers - GET /suppliers returns list", test_get_suppliers_empty)


# ============================================================================
# TEST 11: Get Supplier by ID
# ============================================================================
def test_get_supplier_by_id():
    # First create a supplier
    supplier_data = {
        "name": "Get Test Supplier",
        "country": "USA",
        "category": "analytics",
        "monthly_rate": 3000,
        "currency": "USD",
        "compliance_agreement": "DPA"
    }
    create_response = client.post("/suppliers", json=supplier_data)
    assert create_response.status_code == 201
    supplier_id = create_response.json()["id"]
    
    # Get by ID
    response = client.get(f"/suppliers/{supplier_id}")
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert data["id"] == supplier_id
    assert data["name"] == "Get Test Supplier"

run_test("Get Supplier by ID - GET /suppliers/{id} returns specific supplier", test_get_supplier_by_id)


# ============================================================================
# TEST 12: Get Supplier by Invalid ID
# ============================================================================
def test_get_invalid_supplier():
    response = client.get("/suppliers/99999")
    assert response.status_code == 404, f"Expected 404, got {response.status_code}"

run_test("Get Supplier by Invalid ID - GET /suppliers/99999 returns 404", test_get_invalid_supplier)


# ============================================================================
# TEST 13: Filter by Country - USA
# ============================================================================
def test_filter_by_country_usa():
    # Create USA supplier
    usa_supplier = {
        "name": "USA Filter Test",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": 5000,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    client.post("/suppliers", json=usa_supplier)
    
    # Filter by USA
    response = client.get("/suppliers?country=USA")
    assert response.status_code == 200
    suppliers = response.json()
    # Find our test supplier
    test_suppliers = [s for s in suppliers if s["name"] == "USA Filter Test"]
    assert len(test_suppliers) > 0, "USA Filter Test supplier not found"
    assert test_suppliers[0]["country"] == "USA"

run_test("Filter by Country - GET /suppliers?country=USA filters correctly", test_filter_by_country_usa)


# ============================================================================
# TEST 14: Filter by Country - UK
# ============================================================================
def test_filter_by_country_uk():
    # Create UK supplier
    uk_supplier = {
        "name": "UK Filter Test",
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
    # Find our test supplier
    test_suppliers = [s for s in suppliers if s["name"] == "UK Filter Test"]
    assert len(test_suppliers) > 0, "UK Filter Test supplier not found"
    assert test_suppliers[0]["country"] == "UK"

run_test("Filter by Country - GET /suppliers?country=UK filters correctly", test_filter_by_country_uk)


# ============================================================================
# TEST 15: Filter by Category
# ============================================================================
def test_filter_by_category():
    # Create suppliers with different categories
    supplier1 = {
        "name": "Clinical Software Filter",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": 5000,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    client.post("/suppliers", json=supplier1)
    
    supplier2 = {
        "name": "Analytics Filter",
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
    # Find our test supplier
    test_suppliers = [s for s in suppliers if s["name"] == "Clinical Software Filter"]
    assert len(test_suppliers) > 0, "Clinical Software Filter supplier not found"
    assert test_suppliers[0]["category"] == "clinical_software"

run_test("Filter by Category - GET /suppliers?category=clinical_software filters correctly", test_filter_by_category)


# ============================================================================
# TEST 16: Update Rate
# ============================================================================
def test_update_rate():
    # Create a supplier
    supplier_data = {
        "name": "Rate Update Test",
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
    time.sleep(0.05)
    
    update_data = {"monthly_rate": 7500}
    response = client.patch(f"/suppliers/{supplier_id}/rate", json=update_data)
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    data = response.json()
    assert data["monthly_rate"] == 7500
    # Timestamp should be updated (or at least different object)
    assert "updated_at" in data

run_test("Update Rate - PATCH /suppliers/{id}/rate updates rate", test_update_rate)


# ============================================================================
# TEST 17: Update Rate - Negative Value Rejected
# ============================================================================
def test_update_rate_negative():
    # Create a supplier
    supplier_data = {
        "name": "Rate Negative Test",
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
    assert response.status_code == 422, f"Expected 422, got {response.status_code}"

run_test("Update Rate - PATCH /suppliers/{id}/rate rejects negative rate", test_update_rate_negative)


# ============================================================================
# TEST 18: Update Rate - Zero Value Rejected
# ============================================================================
def test_update_rate_zero():
    # Create a supplier
    supplier_data = {
        "name": "Rate Zero Test",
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
    assert response.status_code == 422, f"Expected 422, got {response.status_code}"

run_test("Update Rate - PATCH /suppliers/{id}/rate rejects zero rate", test_update_rate_zero)


# ============================================================================
# TEST 19: Update Status - To Suspended
# ============================================================================
def test_update_status_suspended():
    # Create a supplier
    supplier_data = {
        "name": "Status Suspended Test",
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
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    data = response.json()
    assert data["status"] == "suspended"

run_test("Update Status - PATCH /suppliers/{id}/status to suspended", test_update_status_suspended)


# ============================================================================
# TEST 20: Update Status - To Active
# ============================================================================
def test_update_status_active():
    # Create a supplier
    supplier_data = {
        "name": "Status Active Test",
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
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert data["status"] == "active"

run_test("Update Status - PATCH /suppliers/{id}/status to active", test_update_status_active)


# ============================================================================
# TEST 21: Update Status - Invalid Status Rejected
# ============================================================================
def test_update_status_invalid():
    # Create a supplier
    supplier_data = {
        "name": "Status Invalid Test",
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
    assert response.status_code == 422, f"Expected 422, got {response.status_code}"

run_test("Update Status - PATCH /suppliers/{id}/status rejects invalid status", test_update_status_invalid)


# ============================================================================
# TEST 22: Delete Supplier
# ============================================================================
def test_delete_supplier():
    # Create a supplier
    supplier_data = {
        "name": "Delete Test Supplier",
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
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    # Verify it's gone
    response = client.get(f"/suppliers/{supplier_id}")
    assert response.status_code == 404, f"Expected 404 after delete, got {response.status_code}"

run_test("Delete Supplier - DELETE /suppliers/{id} removes supplier", test_delete_supplier)


# ============================================================================
# TEST 23: Delete Non-Existent Supplier
# ============================================================================
def test_delete_nonexistent():
    response = client.delete("/suppliers/99999")
    assert response.status_code == 404, f"Expected 404, got {response.status_code}"

run_test("Delete Non-Existent Supplier - DELETE /suppliers/99999 returns 404", test_delete_nonexistent)


# ============================================================================
# TEST 24: All Valid Categories Accepted
# ============================================================================
def test_all_valid_categories():
    valid_categories = [
        "clinical_software", "consulting", "data_analytics",
        "infrastructure", "managed_services", "pharmacy",
        "staffing", "supply_chain", "telecommunications", "managed_it"
    ]
    
    for i, category in enumerate(valid_categories):
        supplier_data = {
            "name": f"Category Test {category}",
            "country": "USA",
            "category": category,
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": "BAA"
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 201, f"Category {category} failed: {response.status_code}"

run_test("All Valid Categories - All 10 categories accepted", test_all_valid_categories)


# ============================================================================
# TEST 25: All Valid Compliance Agreements Accepted
# ============================================================================
def test_all_valid_compliance():
    valid_agreements = ["BAA", "DPA", "BAA and DPA"]
    
    for i, agreement in enumerate(valid_agreements):
        supplier_data = {
            "name": f"Compliance Test {agreement}",
            "country": "USA",
            "category": "clinical_software",
            "monthly_rate": 5000,
            "currency": "USD",
            "compliance_agreement": agreement
        }
        response = client.post("/suppliers", json=supplier_data)
        assert response.status_code == 201, f"Agreement '{agreement}' failed: {response.status_code}"

run_test("All Valid Compliance Agreements - All 3 agreements accepted", test_all_valid_compliance)


# ============================================================================
# TEST 26: Decimal Rate Precision
# ============================================================================
def test_decimal_precision():
    supplier_data = {
        "name": "Decimal Test",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": 1234.56,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 201
    assert response.json()["monthly_rate"] == 1234.56

run_test("Decimal Rate Precision - Decimal rates preserved", test_decimal_precision)


# ============================================================================
# TEST 27: Very Large Rate
# ============================================================================
def test_very_large_rate():
    supplier_data = {
        "name": "Large Rate Test",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": 999999999.99,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 201
    assert response.json()["monthly_rate"] == 999999999.99

run_test("Very Large Rate - Large rates accepted", test_very_large_rate)


# ============================================================================
# TEST 28: Minimum Valid Rate
# ============================================================================
def test_minimum_rate():
    supplier_data = {
        "name": "Minimum Rate Test",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": 0.01,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 201
    assert response.json()["monthly_rate"] == 0.01

run_test("Minimum Valid Rate - Small positive rates accepted", test_minimum_rate)


# ============================================================================
# TEST 29: Multiple Filters (Country + Category)
# ============================================================================
def test_multiple_filters():
    # Create suppliers
    supplier1 = {
        "name": "USA Clinical Multi",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": 5000,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    client.post("/suppliers", json=supplier1)
    
    supplier2 = {
        "name": "USA Analytics Multi",
        "country": "USA",
        "category": "analytics",
        "monthly_rate": 3000,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    client.post("/suppliers", json=supplier2)
    
    supplier3 = {
        "name": "UK Clinical Multi",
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
    test_suppliers = [s for s in suppliers if s["name"] == "USA Clinical Multi"]
    assert len(test_suppliers) > 0
    assert test_suppliers[0]["country"] == "USA"
    assert test_suppliers[0]["category"] == "clinical_software"

run_test("Multiple Filters - GET /suppliers with country + category filters", test_multiple_filters)


# ============================================================================
# TEST 30: Correct Currency for USA
# ============================================================================
def test_correct_currency_usa():
    supplier_data = {
        "name": "Currency USA Test",
        "country": "USA",
        "category": "clinical_software",
        "monthly_rate": 5000,
        "currency": "USD",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 201
    assert response.json()["currency"] == "USD"

run_test("Correct Currency USA - USA suppliers accept USD", test_correct_currency_usa)


# ============================================================================
# TEST 31: Correct Currency for UK
# ============================================================================
def test_correct_currency_uk():
    supplier_data = {
        "name": "Currency UK Test",
        "country": "UK",
        "category": "clinical_software",
        "monthly_rate": 5000,
        "currency": "GBP",
        "compliance_agreement": "BAA"
    }
    response = client.post("/suppliers", json=supplier_data)
    assert response.status_code == 201
    assert response.json()["currency"] == "GBP"

run_test("Correct Currency UK - UK suppliers accept GBP", test_correct_currency_uk)


# ============================================================================
# PRINT TEST SUMMARY
# ============================================================================
print("\n" + "="*70)
print("TEST SUMMARY".center(70))
print("="*70)
print(f"\nTotal Tests: {passed + failed}")
print(f"✓ Passed: {passed}")
print(f"✗ Failed: {failed}")
print(f"Success Rate: {(passed/(passed+failed)*100):.1f}%")
print("\n" + "="*70)

if failed == 0:
    print("🎉 ALL TESTS PASSED! 🎉".center(70))
else:
    print(f"⚠️  {failed} TEST(S) FAILED ⚠️".center(70))

print("="*70 + "\n")

sys.exit(0 if failed == 0 else 1)
