"""Request and response contracts for inventory routes."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class MedicalSupplyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(min_length=1, max_length=50)
    category: Literal["ppe", "wound_care", "diagnostics", "medications", "consumables"]
    unit: str = Field(min_length=1, max_length=30)
    country: Literal["US", "UK"]

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class MedicalSupplyResponse(BaseModel):
    id: int
    name: str
    sku: str
    category: str
    unit: str
    country: Literal["US", "UK"]
    current_stock: int

    model_config = ConfigDict(from_attributes=True)


class SupplyDeliveryCreate(BaseModel):
    supply_id: int = Field(gt=0)
    quantity: int = Field(gt=0)
    vendor_name: str = Field(min_length=1, max_length=200)
    clinic_id: int = Field(ge=1, le=12)

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class SupplyConsumptionCreate(BaseModel):
    supply_id: int = Field(gt=0)
    quantity: int = Field(gt=0)
    consumption_type: Literal["clinical_use", "expiry_waste"]
    clinic_id: int = Field(ge=1, le=12)

    model_config = ConfigDict(extra="forbid")


class SupplyDeliveryResponse(BaseModel):
    id: int
    supply_id: int
    quantity: int
    vendor_name: str
    clinic_id: int
    created_at: datetime
    user_uuid: str
    supply: MedicalSupplyResponse


class SupplyConsumptionResponse(BaseModel):
    id: int
    supply_id: int
    quantity: int
    consumption_type: Literal["clinical_use", "expiry_waste"]
    clinic_id: int
    created_at: datetime
    user_uuid: str
    supply: MedicalSupplyResponse


class SupplyOrderListResponse(BaseModel):
    deliveries: list[SupplyDeliveryResponse]
    consumptions: list[SupplyConsumptionResponse]
