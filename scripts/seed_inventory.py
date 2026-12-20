"""Idempotently seed the HealthCore inventory catalogue and sample movements."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from sqlmodel import Session, select

from services.healthcore_api.database.auth import AuthDatabase
from services.healthcore_api.database.inventory import get_engine, initialize_inventory_database
from services.healthcore_api.models.inventory import MedicalSupply, SupplyConsumption, SupplyDelivery

ROOT_ENV = Path(__file__).resolve().parents[1] / ".env"


SUPPLIES: list[dict[str, str]] = [
    {"name": "Nitrile gloves (box of 100)", "sku": "HCR-PPE-001", "category": "ppe", "unit": "box", "country": "US"},
    {"name": "Surgical mask (pack of 50)", "sku": "HCR-PPE-002", "category": "ppe", "unit": "pack", "country": "UK"},
    {"name": "Adhesive wound dressing", "sku": "HCR-WND-001", "category": "wound_care", "unit": "box", "country": "US"},
    {"name": "Rapid strep test kit", "sku": "HCR-DIAG-001", "category": "diagnostics", "unit": "unit", "country": "US"},
    {"name": "Blood glucose test strips (50)", "sku": "HCR-DIAG-002", "category": "diagnostics", "unit": "box", "country": "UK"},
    {"name": "0.9% Saline solution 500ml", "sku": "HCR-MED-001", "category": "medications", "unit": "vial", "country": "US"},
]


def seed_inventory() -> dict[str, int]:
    """Insert missing catalogue and sample movements, using a real TinyDB UUID."""
    # Support invocation from any cwd without overriding Codespaces/env secrets.
    load_dotenv(ROOT_ENV, override=False)
    auth_db = AuthDatabase()
    try:
        users = auth_db.get_all_users()
        if not users:
            raise RuntimeError("Create a TinyDB user through POST /users before seeding inventory")
        user = users[0]
        # get_user_by_id adds a stable UUID to legacy users without changing their identity.
        user = auth_db.get_user_by_id(int(user["id"]))
        if user is None or not user.get("uuid"):
            raise RuntimeError("Unable to get a TinyDB UUID for inventory seed audit fields")
        user_uuid = str(user["uuid"])
    finally:
        auth_db.close()

    initialize_inventory_database()
    with Session(get_engine()) as session:
        supplies_by_sku: dict[str, MedicalSupply] = {}
        inserted_supplies = 0
        for data in SUPPLIES:
            supply = session.exec(select(MedicalSupply).where(MedicalSupply.sku == data["sku"])).first()
            if supply is None:
                supply = MedicalSupply(**data)
                session.add(supply)
                session.flush()
                inserted_supplies += 1
            supplies_by_sku[data["sku"]] = supply
        session.commit()

        deliveries: list[dict[str, Any]] = [
            {"sku": "HCR-PPE-001", "quantity": 100, "vendor_name": "MedLine Industries", "clinic_id": 1},
            {"sku": "HCR-PPE-001", "quantity": 50, "vendor_name": "Bound Tree Medical", "clinic_id": 10},
            {"sku": "HCR-PPE-002", "quantity": 80, "vendor_name": "Cardinal Health UK", "clinic_id": 11},
            {"sku": "HCR-WND-001", "quantity": 40, "vendor_name": "MedLine Industries", "clinic_id": 2},
        ]
        consumptions: list[dict[str, Any]] = [
            {"sku": "HCR-PPE-001", "quantity": 20, "consumption_type": "clinical_use", "clinic_id": 1},
            {"sku": "HCR-PPE-001", "quantity": 5, "consumption_type": "expiry_waste", "clinic_id": 10},
            {"sku": "HCR-PPE-002", "quantity": 10, "consumption_type": "clinical_use", "clinic_id": 11},
        ]
        inserted_deliveries = 0
        for item in deliveries:
            supply = supplies_by_sku[item["sku"]]
            query = select(SupplyDelivery).where(
                SupplyDelivery.supply_id == supply.id,
                SupplyDelivery.quantity == item["quantity"],
                SupplyDelivery.vendor_name == item["vendor_name"],
                SupplyDelivery.clinic_id == item["clinic_id"],
                SupplyDelivery.user_uuid == user_uuid,
            )
            if session.exec(query).first() is None:
                session.add(SupplyDelivery(
                    supply_id=int(supply.id), quantity=item["quantity"],
                    vendor_name=item["vendor_name"], clinic_id=item["clinic_id"], user_uuid=user_uuid,
                ))
                inserted_deliveries += 1
        inserted_consumptions = 0
        for item in consumptions:
            supply = supplies_by_sku[item["sku"]]
            query = select(SupplyConsumption).where(
                SupplyConsumption.supply_id == supply.id,
                SupplyConsumption.quantity == item["quantity"],
                SupplyConsumption.consumption_type == item["consumption_type"],
                SupplyConsumption.clinic_id == item["clinic_id"],
                SupplyConsumption.user_uuid == user_uuid,
            )
            if session.exec(query).first() is None:
                session.add(SupplyConsumption(
                    supply_id=int(supply.id), quantity=item["quantity"],
                    consumption_type=item["consumption_type"], clinic_id=item["clinic_id"], user_uuid=user_uuid,
                ))
                inserted_consumptions += 1
        session.commit()
        return {
            "supplies_inserted": inserted_supplies,
            "deliveries_inserted": inserted_deliveries,
            "consumptions_inserted": inserted_consumptions,
        }


if __name__ == "__main__":
    counts = seed_inventory()
    print("Inventory seed complete:", counts)
