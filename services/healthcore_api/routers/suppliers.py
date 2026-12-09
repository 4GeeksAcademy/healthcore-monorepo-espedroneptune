"""HTTP routes for supplier management."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from ..database.suppliers import SupplierDatabase, close_database
from ..dependencies import get_supplier_database
from ..auth_dependencies import get_current_user
from ..schemas.suppliers import (
    SupplierCreate,
    SupplierRateUpdate,
    SupplierResponse,
    SupplierStatusUpdate,
)

router = APIRouter(dependencies=[Depends(get_current_user)])


def close_database_connection() -> None:
    """Release the supplier database resource during API shutdown."""
    close_database()


@router.post("", response_model=SupplierResponse, status_code=201)
def create_supplier(
    supplier: SupplierCreate,
    db: SupplierDatabase = Depends(get_supplier_database),
) -> SupplierResponse:
    supplier_data = supplier.model_dump(mode="json")
    supplier_data["updated_at"] = datetime.now().isoformat()
    doc_id = db.insert_supplier(supplier_data)
    created = db.get_supplier_by_id(doc_id)
    return SupplierResponse(**created)


@router.get("", response_model=list[SupplierResponse])
def list_suppliers(
    country: Annotated[str | None, Query(description="Filter by country (USA or UK)")] = None,
    category: Annotated[str | None, Query(description="Filter by category")] = None,
    db: SupplierDatabase = Depends(get_supplier_database),
) -> list[SupplierResponse]:
    suppliers = db.get_all_suppliers(country=country, category=category)
    return [SupplierResponse(**supplier) for supplier in suppliers]


@router.get("/{supplier_id}", response_model=SupplierResponse)
def get_supplier(
    supplier_id: int,
    db: SupplierDatabase = Depends(get_supplier_database),
) -> SupplierResponse:
    supplier = db.get_supplier_by_id(supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return SupplierResponse(**supplier)


@router.patch("/{supplier_id}/rate", response_model=SupplierResponse)
def update_supplier_rate(
    supplier_id: int,
    rate_update: SupplierRateUpdate,
    db: SupplierDatabase = Depends(get_supplier_database),
) -> SupplierResponse:
    if db.get_supplier_by_id(supplier_id) is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    db.update_supplier_rate(supplier_id, rate_update.monthly_rate)
    return SupplierResponse(**db.get_supplier_by_id(supplier_id))


@router.patch("/{supplier_id}/status", response_model=SupplierResponse)
def update_supplier_status(
    supplier_id: int,
    status_update: SupplierStatusUpdate,
    db: SupplierDatabase = Depends(get_supplier_database),
) -> SupplierResponse:
    if db.get_supplier_by_id(supplier_id) is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    db.update_supplier_status(supplier_id, status_update.status.value)
    return SupplierResponse(**db.get_supplier_by_id(supplier_id))


@router.delete("/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_supplier(
    supplier_id: int,
    db: SupplierDatabase = Depends(get_supplier_database),
) -> Response:
    if db.get_supplier_by_id(supplier_id) is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    db.delete_supplier(supplier_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
