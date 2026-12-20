"""SQLModel tables for medical supplies and their stock movements."""

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, Column, DateTime, String, UniqueConstraint
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp for newly recorded movements."""
    return datetime.now(timezone.utc)


class MedicalSupply(SQLModel, table=True):
    """A medical supply catalogue entry; stock is derived from its movements."""

    __tablename__ = "medical_supplies"
    __table_args__ = (
        CheckConstraint("country IN ('US', 'UK')", name="ck_medical_supplies_country"),
        CheckConstraint(
            "category IN ('ppe', 'wound_care', 'diagnostics', 'medications', 'consumables')",
            name="ck_medical_supplies_category",
        ),
        UniqueConstraint("sku", name="uq_medical_supplies_sku"),
    )

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(sa_column=Column(String(50), nullable=False, unique=True, index=True))
    category: str = Field(min_length=1, max_length=50)
    unit: str = Field(min_length=1, max_length=30)
    country: str = Field(sa_column=Column(String(2), nullable=False))


class SupplyDelivery(SQLModel, table=True):
    """A received vendor shipment; not a stored inventory balance."""

    __tablename__ = "supply_deliveries"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_supply_deliveries_quantity_positive"),
        CheckConstraint("clinic_id BETWEEN 1 AND 12", name="ck_supply_deliveries_clinic_range"),
    )

    id: int | None = Field(default=None, primary_key=True)
    supply_id: int = Field(foreign_key="medical_supplies.id", index=True)
    quantity: int = Field(gt=0)
    vendor_name: str = Field(min_length=1, max_length=200)
    clinic_id: int = Field(ge=1, le=12, index=True)
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False, default=utc_now),
    )
    user_uuid: str = Field(sa_column=Column(String(36), nullable=False, index=True))


class SupplyConsumption(SQLModel, table=True):
    """A clinical-use or expiry-waste movement that reduces available stock."""

    __tablename__ = "supply_consumptions"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_supply_consumptions_quantity_positive"),
        CheckConstraint("clinic_id BETWEEN 1 AND 12", name="ck_supply_consumptions_clinic_range"),
        CheckConstraint(
            "consumption_type IN ('clinical_use', 'expiry_waste')",
            name="ck_supply_consumptions_type",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    supply_id: int = Field(foreign_key="medical_supplies.id", index=True)
    quantity: int = Field(gt=0)
    consumption_type: str = Field(max_length=30)
    clinic_id: int = Field(ge=1, le=12, index=True)
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False, default=utc_now),
    )
    user_uuid: str = Field(sa_column=Column(String(36), nullable=False, index=True))
