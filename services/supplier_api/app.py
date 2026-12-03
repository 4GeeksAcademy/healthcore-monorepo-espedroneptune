"""
FastAPI application for the Supplier Management System.

This module defines the HTTP endpoints that allow users to:
- Register new suppliers (POST)
- List suppliers with filtering (GET)
- Get individual supplier details (GET by ID)
- Update supplier rates (PATCH)
- Update supplier status (PATCH)
- Delete suppliers (DELETE)

Key concepts:
- FastAPI: Modern Python web framework with automatic validation and documentation
- HTTP methods: GET (retrieve), POST (create), PATCH (update), DELETE (remove)
- Path parameters: /suppliers/{id} captures the ID from the URL
- Query parameters: /suppliers?country=USA filters results
- Status codes: 200 success, 201 created, 400 bad request, 404 not found, 422 validation error
"""

from datetime import datetime
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .models import (
    SupplierCreate,
    SupplierResponse,
    SupplierRateUpdate,
    SupplierStatusUpdate,
)
from .database import get_database


# Create the FastAPI application
app = FastAPI(
    title="HealthCore Supplier Management API",
    description="API for managing healthcare suppliers across USA and UK locations",
    version="1.0.0",
)

# Enable CORS so the frontend can call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to specific domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# CRUD Endpoints
# =============================================================================


@app.post("/suppliers", response_model=SupplierResponse, status_code=201)
def create_supplier(supplier: SupplierCreate):
    """
    Create a new supplier.
    
    Pydantic automatically validates:
    - All required fields are present
    - Data types are correct
    - Rate is positive (> 0)
    - Status is valid (active or suspended)
    - Categories are valid
    - Country-currency combination is valid
    
    If validation fails, Pydantic returns HTTP 422 with error details.
    
    Args:
        supplier: SupplierCreate object (from request body)
        
    Returns:
        SupplierResponse with generated ID and updated_at timestamp
    """
    db = get_database()
    
    # Prepare supplier data for database storage
    supplier_data = supplier.model_dump()
    supplier_data["updated_at"] = datetime.now().isoformat()
    
    # Insert into database and get the generated ID
    doc_id = db.insert_supplier(supplier_data)
    
    # Retrieve and return the created supplier with its ID
    created = db.get_supplier_by_id(doc_id)
    return SupplierResponse(**created)


@app.get("/suppliers", response_model=list[SupplierResponse])
def list_suppliers(
    country: str = Query(None, description="Filter by country (USA or UK)"),
    category: str = Query(None, description="Filter by category"),
):
    """
    List all suppliers with optional filtering.
    
    Query parameters allow clients to:
    - Filter by country: ?country=USA or ?country=UK
    - Filter by category: ?category=medical_supplies
    - Combine filters: ?country=USA&category=it_infrastructure
    
    Args:
        country: Optional country filter
        category: Optional category filter
        
    Returns:
        List of SupplierResponse objects
    """
    db = get_database()
    suppliers = db.get_all_suppliers(country=country, category=category)
    return [SupplierResponse(**s) for s in suppliers]


@app.get("/suppliers/{supplier_id}", response_model=SupplierResponse)
def get_supplier(supplier_id: int):
    """
    Get a single supplier by ID.
    
    Args:
        supplier_id: TinyDB document ID (from URL path)
        
    Returns:
        SupplierResponse for the requested supplier
        
    Raises:
        HTTPException 404: Supplier not found
    """
    db = get_database()
    supplier = db.get_supplier_by_id(supplier_id)
    
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    return SupplierResponse(**supplier)


@app.patch("/suppliers/{supplier_id}/rate", response_model=SupplierResponse)
def update_supplier_rate(supplier_id: int, rate_update: SupplierRateUpdate):
    """
    Update a supplier's monthly rate.
    
    Pydantic validates that the new rate is positive.
    The backend records the update timestamp for audit trails.
    
    Args:
        supplier_id: TinyDB document ID
        rate_update: Object containing new monthly_rate
        
    Returns:
        Updated SupplierResponse
        
    Raises:
        HTTPException 404: Supplier not found
    """
    db = get_database()
    
    # Check supplier exists
    supplier = db.get_supplier_by_id(supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    # Update rate and timestamp
    db.update_supplier_rate(supplier_id, rate_update.monthly_rate)
    
    # Retrieve and return updated supplier
    updated = db.get_supplier_by_id(supplier_id)
    return SupplierResponse(**updated)


@app.patch("/suppliers/{supplier_id}/status", response_model=SupplierResponse)
def update_supplier_status(supplier_id: int, status_update: SupplierStatusUpdate):
    """
    Update a supplier's status (active or suspended).
    
    Pydantic validates that the status is one of the allowed values.
    
    Args:
        supplier_id: TinyDB document ID
        status_update: Object containing new status
        
    Returns:
        Updated SupplierResponse
        
    Raises:
        HTTPException 404: Supplier not found
    """
    db = get_database()
    
    # Check supplier exists
    supplier = db.get_supplier_by_id(supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    # Update status and timestamp
    db.update_supplier_status(supplier_id, status_update.status.value)
    
    # Retrieve and return updated supplier
    updated = db.get_supplier_by_id(supplier_id)
    return SupplierResponse(**updated)


@app.delete("/suppliers/{supplier_id}", status_code=204)
def delete_supplier(supplier_id: int):
    """
    Delete a supplier by ID.
    
    Note: In production, suppliers are typically not deleted but suspended.
    However, this endpoint is included for API completeness per the briefing.
    
    Args:
        supplier_id: TinyDB document ID
        
    Raises:
        HTTPException 404: Supplier not found
    """
    db = get_database()
    
    # Check supplier exists
    supplier = db.get_supplier_by_id(supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    # Delete from database
    db.delete_supplier(supplier_id)


# =============================================================================
# Health check endpoint
# =============================================================================


@app.get("/health")
def health_check():
    """
    Simple health check endpoint.
    Returns 200 OK if the API is running.
    """
    return {"status": "healthy", "service": "supplier-management-api"}


# =============================================================================
# Automatic API documentation
# =============================================================================
# FastAPI automatically generates interactive API docs at:
# - http://localhost:8000/docs (Swagger UI)
# - http://localhost:8000/redoc (ReDoc)
#
# These are great for testing endpoints during development!
