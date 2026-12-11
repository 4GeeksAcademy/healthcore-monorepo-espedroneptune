"""
Pydantic models for Supplier data validation.

This module defines the data structures for suppliers and validates them using Pydantic.
Key concepts:
- Type hints: Tell Python what types variables should be
- Pydantic: Validates data before it reaches the database
- Enums: Restricted lists of valid values (categories, statuses)
- Field validation: Custom rules beyond type checking
"""

from typing import Optional
from datetime import date, datetime
from enum import Enum
from pydantic import BaseModel, EmailStr, Field, field_validator


# Valid product categories (enum values from BRIEFING_supplier.md)
class SupplierCategory(str, Enum):
    """Valid product/service categories that suppliers can provide."""
    MEDICAL_SUPPLIES = "medical_supplies"
    LABORATORY_SERVICES = "laboratory_services"
    PHARMACEUTICAL = "pharmaceutical"
    CLINICAL_SOFTWARE = "clinical_software"
    IT_INFRASTRUCTURE = "it_infrastructure"
    HR_AND_PAYROLL_SOFTWARE = "hr_and_payroll_software"
    CLEANING_AND_FACILITIES = "cleaning_and_facilities"
    PATIENT_COMMUNICATION = "patient_communication"
    BILLING_AND_CODING_SOFTWARE = "billing_and_coding_software"
    TRAINING_PLATFORMS = "training_platforms"


# Valid supplier statuses (enum values from BRIEFING_supplier.md)
class SupplierStatus(str, Enum):
    """Allowed supplier statuses. Suspension preserves history (soft delete)."""
    ACTIVE = "active"
    SUSPENDED = "suspended"


# Valid countries (tied to currency)
class SupplierCountry(str, Enum):
    """Countries and their associated currencies."""
    USA = "USA"
    UK = "UK"


# Valid currencies
class Currency(str, Enum):
    """Currencies by country."""
    USD = "USD"  # For USA suppliers
    GBP = "GBP"  # For UK suppliers


class SupplierCreate(BaseModel):
    """
    Data model for creating a new supplier.
    
    This model is used for API requests (POST /suppliers).
    The backend generates 'updated_at' and the database generates 'id'.
    """
    name: str = Field(..., min_length=1, description="Supplier trade name")
    country: SupplierCountry = Field(..., description="Contract country (USA or UK)")
    categories: list[SupplierCategory] = Field(
        ..., 
        min_items=1, 
        description="At least one product/service category"
    )
    monthly_rate: float = Field(..., gt=0, description="Monthly cost (must be positive)")
    currency: Currency = Field(..., description="Currency (USD for USA, GBP for UK)")
    status: SupplierStatus = Field(default=SupplierStatus.ACTIVE, description="Active or suspended")
    compliance_agreement: Optional[str] = Field(
        default=None, 
        description="BAA, DPA, both, or null"
    )
    contract_renewal_date: Optional[str] = Field(
        default=None, 
        description="YYYY-MM-DD format"
    )
    contact_email: Optional[EmailStr] = Field(default=None, description="Supplier account manager email")
    notes: Optional[str] = Field(default=None, description="Internal notes")

    @field_validator("name")
    @classmethod
    def validate_name_not_blank(cls, value: str) -> str:
        """Reject names that contain no non-whitespace characters."""
        value = value.strip()
        if not value:
            raise ValueError("Supplier name must not be blank")
        return value

    @field_validator("contract_renewal_date")
    @classmethod
    def validate_contract_renewal_date(cls, value: Optional[str]) -> Optional[str]:
        """Require a real calendar date in the existing YYYY-MM-DD format."""
        if value is None:
            return None
        if not value.strip():
            raise ValueError("Contract renewal date must not be blank")
        try:
            date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Contract renewal date must be a valid YYYY-MM-DD date") from exc
        if len(value) != 10:
            raise ValueError("Contract renewal date must be a valid YYYY-MM-DD date")
        return value

    @field_validator("contact_email", mode="before")
    @classmethod
    def reject_blank_contact_email(cls, value: Optional[str]) -> Optional[str]:
        """Reject whitespace-only contact values while leaving null optional."""
        if isinstance(value, str) and not value.strip():
            raise ValueError("Contact email must not be blank")
        return value

    @field_validator("currency")
    @classmethod
    def validate_currency_matches_country(cls, currency: Currency, info) -> Currency:
        """
        Business rule: USA suppliers use USD, UK suppliers use GBP.
        
        This validator runs after the currency field is parsed.
        'info.data' gives us access to other fields in the request.
        """
        if "country" in info.data:
            country = info.data["country"]
            if country == SupplierCountry.USA and currency != Currency.USD:
                raise ValueError("USA suppliers must use USD currency")
            if country == SupplierCountry.UK and currency != Currency.GBP:
                raise ValueError("UK suppliers must use GBP currency")
        return currency

    @field_validator("compliance_agreement")
    @classmethod
    def validate_compliance_agreement(cls, value: Optional[str]) -> Optional[str]:
        """Compliance agreement must be one of: BAA, DPA, both, or null."""
        if value is not None and value not in ["BAA", "DPA", "both"]:
            raise ValueError("Compliance agreement must be BAA, DPA, both, or null")
        return value


class SupplierRateUpdate(BaseModel):
    """Data model for updating a supplier's monthly rate."""
    monthly_rate: float = Field(..., gt=0, description="New monthly rate (must be positive)")


class SupplierStatusUpdate(BaseModel):
    """Data model for updating a supplier's status."""
    status: SupplierStatus = Field(..., description="New status (active or suspended)")


class SupplierResponse(BaseModel):
    """
    Data model for API responses (returned from GET endpoints).
    
    Includes the TinyDB-generated 'id' and backend-generated 'updated_at'.
    Clients see this structure in GET responses, but cannot set these fields in POST/PATCH.
    """
    id: int = Field(..., description="TinyDB-generated document ID")
    name: str
    country: SupplierCountry
    categories: list[SupplierCategory]
    monthly_rate: float
    currency: Currency
    status: SupplierStatus
    updated_at: datetime
    compliance_agreement: Optional[str] = None
    contract_renewal_date: Optional[str] = None
    contact_email: Optional[str] = None
    notes: Optional[str] = None

    class Config:
        # Pydantic V2: Use json_encoders to handle datetime serialization for TinyDB
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
