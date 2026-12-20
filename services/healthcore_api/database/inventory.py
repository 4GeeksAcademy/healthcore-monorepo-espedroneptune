"""SQLModel database session setup and inventory persistence helpers."""

import os
from collections.abc import Generator
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine, func, select
from sqlmodel import Session, SQLModel

from ..models.inventory import MedicalSupply, SupplyConsumption, SupplyDelivery

_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create the PostgreSQL engine lazily so auth-only endpoints need no SQL DB."""
    # Resolve the repository-root file independent of the caller's cwd. Existing
    # process environment values (including Codespaces secrets) take precedence.
    load_dotenv(_ROOT_ENV, override=False)
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is required for inventory endpoints")
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(database_url, pool_pre_ping=True, pool_recycle=1800)


def get_session() -> Generator[Session, None, None]:
    """Yield a request-scoped SQLModel session; easy to override in tests."""
    with Session(get_engine()) as session:
        yield session


def initialize_inventory_database() -> None:
    """Create only inventory tables; never create or alter auth tables."""
    SQLModel.metadata.create_all(
        get_engine(),
        tables=[MedicalSupply.__table__, SupplyDelivery.__table__, SupplyConsumption.__table__],
    )


def current_stock(session: Session, supply_id: int) -> int:
    """Calculate stock from deliveries minus consumptions; no balance is stored."""
    received = session.exec(
        select(func.coalesce(func.sum(SupplyDelivery.quantity), 0)).where(
            SupplyDelivery.supply_id == supply_id
        )
    ).scalar_one()
    consumed = session.exec(
        select(func.coalesce(func.sum(SupplyConsumption.quantity), 0)).where(
            SupplyConsumption.supply_id == supply_id
        )
    ).scalar_one()
    return int(received) - int(consumed)


def current_stocks(session: Session) -> dict[int, int]:
    """Calculate net stock for every supply with movements in two grouped queries."""
    delivered = dict(
        session.exec(
            select(SupplyDelivery.supply_id, func.sum(SupplyDelivery.quantity)).group_by(
                SupplyDelivery.supply_id
            )
        ).all()
    )
    consumed = dict(
        session.exec(
            select(SupplyConsumption.supply_id, func.sum(SupplyConsumption.quantity)).group_by(
                SupplyConsumption.supply_id
            )
        ).all()
    )
    supply_ids = set(delivered) | set(consumed)
    return {supply_id: int(delivered.get(supply_id, 0) or 0) - int(consumed.get(supply_id, 0) or 0) for supply_id in supply_ids}
