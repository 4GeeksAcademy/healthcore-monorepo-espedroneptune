"""Authenticated medical supply catalogue and stock-movement endpoints."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from ..auth_dependencies import get_current_user
from ..database.inventory import current_stock, current_stocks, get_engine, get_session
from ..models.inventory import MedicalSupply, SupplyConsumption, SupplyDelivery
from ..schemas.inventory import (
    MedicalSupplyCreate,
    MedicalSupplyResponse,
    SupplyConsumptionCreate,
    SupplyConsumptionResponse,
    SupplyDeliveryCreate,
    SupplyDeliveryResponse,
    SupplyOrderListResponse,
)

router = APIRouter(prefix="/inventory", tags=["inventory"], dependencies=[Depends(get_current_user)])


def close_database_connection() -> None:
    """Release pooled PostgreSQL connections during app shutdown."""
    if get_engine.cache_info().currsize:
        get_engine().dispose()
        get_engine.cache_clear()


def _supply_response(supply: MedicalSupply, stock: int) -> MedicalSupplyResponse:
    return MedicalSupplyResponse.model_validate(
        {**supply.model_dump(), "id": supply.id, "current_stock": stock}
    )


def _supply_or_404(session: Session, supply_id: int) -> MedicalSupply:
    supply = session.get(MedicalSupply, supply_id)
    if supply is None:
        raise HTTPException(status_code=404, detail="Medical supply not found")
    return supply


def _movement_supply(session: Session, supply_id: int, stock: int) -> MedicalSupplyResponse:
    return _supply_response(_supply_or_404(session, supply_id), stock)


@router.get("/products", response_model=list[MedicalSupplyResponse])
def list_products(session: Annotated[Session, Depends(get_session)]) -> list[MedicalSupplyResponse]:
    supplies = session.exec(select(MedicalSupply).order_by(MedicalSupply.id)).all()
    stocks = current_stocks(session)
    return [_supply_response(supply, stocks.get(int(supply.id), 0)) for supply in supplies]


@router.post("/products", response_model=MedicalSupplyResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: MedicalSupplyCreate,
    session: Annotated[Session, Depends(get_session)],
) -> MedicalSupplyResponse:
    supply = MedicalSupply(**payload.model_dump())
    session.add(supply)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="A supply with this SKU already exists") from exc
    session.refresh(supply)
    return _supply_response(supply, 0)


@router.get("/products/{supply_id}", response_model=MedicalSupplyResponse)
def get_product(
    supply_id: int,
    session: Annotated[Session, Depends(get_session)],
) -> MedicalSupplyResponse:
    supply = _supply_or_404(session, supply_id)
    return _supply_response(supply, current_stock(session, supply_id))


@router.post("/orders/inbound", response_model=SupplyDeliveryResponse, status_code=status.HTTP_201_CREATED)
def create_delivery(
    payload: SupplyDeliveryCreate,
    session: Annotated[Session, Depends(get_session)],
    user: Annotated[dict[str, Any], Depends(get_current_user)],
) -> SupplyDeliveryResponse:
    _supply_or_404(session, payload.supply_id)
    delivery = SupplyDelivery(**payload.model_dump(), user_uuid=str(user["uuid"]))
    session.add(delivery)
    session.commit()
    session.refresh(delivery)
    return SupplyDeliveryResponse(
        **delivery.model_dump(),
        supply=_movement_supply(session, delivery.supply_id, current_stock(session, delivery.supply_id)),
    )


@router.post("/orders/outbound", response_model=SupplyConsumptionResponse, status_code=status.HTTP_201_CREATED)
def create_consumption(
    payload: SupplyConsumptionCreate,
    session: Annotated[Session, Depends(get_session)],
    user: Annotated[dict[str, Any], Depends(get_current_user)],
) -> SupplyConsumptionResponse:
    # Lock the catalogue row so two simultaneous consumptions cannot both spend
    # the same available units before either transaction commits.
    supply = session.exec(
        select(MedicalSupply)
        .where(MedicalSupply.id == payload.supply_id)
        .with_for_update()
    ).first()
    if supply is None:
        raise HTTPException(status_code=404, detail="Medical supply not found")
    available = current_stock(session, payload.supply_id)
    if payload.quantity > available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Insufficient stock for supply '{supply.name}'. Available: {available}, "
                f"requested: {payload.quantity}."
            ),
        )
    consumption = SupplyConsumption(**payload.model_dump(), user_uuid=str(user["uuid"]))
    session.add(consumption)
    session.commit()
    session.refresh(consumption)
    return SupplyConsumptionResponse(
        **consumption.model_dump(),
        supply=_movement_supply(session, consumption.supply_id, current_stock(session, consumption.supply_id)),
    )


@router.get("/orders", response_model=SupplyOrderListResponse)
def list_orders(
    session: Annotated[Session, Depends(get_session)],
) -> SupplyOrderListResponse:
    deliveries = session.exec(select(SupplyDelivery).order_by(SupplyDelivery.id)).all()
    consumptions = session.exec(select(SupplyConsumption).order_by(SupplyConsumption.id)).all()
    supplies_by_id = {
        int(supply.id): supply
        for supply in session.exec(select(MedicalSupply)).all()
    }
    stocks = current_stocks(session)
    delivery_responses = [
        SupplyDeliveryResponse(
            **delivery.model_dump(),
            supply=_supply_response(
                supplies_by_id[delivery.supply_id], stocks.get(delivery.supply_id, 0)
            ),
        )
        for delivery in deliveries
    ]
    consumption_responses = [
        SupplyConsumptionResponse(
            **consumption.model_dump(),
            supply=_supply_response(
                supplies_by_id[consumption.supply_id],
                stocks.get(consumption.supply_id, 0),
            ),
        )
        for consumption in consumptions
    ]
    return SupplyOrderListResponse(deliveries=delivery_responses, consumptions=consumption_responses)
