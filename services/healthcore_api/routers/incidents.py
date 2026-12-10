"""Authenticated incident register, workflow, and aggregate endpoints."""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import ValidationError

from ..auth_dependencies import get_current_user
from ..database.incidents import IncidentDatabase, close_database, get_database
from ..schemas.incidents import (
    IncidentBranch,
    IncidentCategory,
    IncidentCreate,
    IncidentOrigin,
    IncidentRecord,
    IncidentStatus,
    IncidentStatusUpdate,
    IncidentSummary,
)

router = APIRouter(prefix="/api/incidents", tags=["incidents"], dependencies=[Depends(get_current_user)])


def close_database_connection() -> None:
    """Close the incident TinyDB connection on application shutdown."""
    close_database()


def get_incident_database() -> IncidentDatabase:
    """Provide incident database adapter for route dependency overrides."""
    return get_database()


def _record(raw: dict) -> IncidentRecord:
    try:
        return IncidentRecord.model_validate(raw)
    except ValidationError as exc:
        # Never emit malformed stored values (which could contain free text).
        raise HTTPException(status_code=500, detail="Stored incident could not be read") from exc


@router.post("", response_model=IncidentRecord, status_code=201)
def create_incident(
    payload: IncidentCreate,
    db: Annotated[IncidentDatabase, Depends(get_incident_database)],
) -> IncidentRecord:
    now = datetime.now(timezone.utc).isoformat()
    raw = db.create({
        **payload.model_dump(mode="json"),
        "status": IncidentStatus.OPEN.value,
        "created_at": now,
        "updated_at": now,
    })
    return _record(raw)


@router.get("", response_model=list[IncidentRecord])
def list_incidents(
    db: Annotated[IncidentDatabase, Depends(get_incident_database)],
    status: Annotated[IncidentStatus | None, Query()] = None,
    category: Annotated[IncidentCategory | None, Query()] = None,
    origin: Annotated[IncidentOrigin | None, Query()] = None,
    branch: Annotated[IncidentBranch | None, Query()] = None,
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
) -> list[IncidentRecord]:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=400, detail="date_from must be on or before date_to")
    start = datetime.combine(date_from, time.min, tzinfo=timezone.utc) if date_from else None
    end = datetime.combine(date_to, time.max, tzinfo=timezone.utc) if date_to else None
    records = db.list(
        status=status.value if status else None,
        category=category.value if category else None,
        origin=origin.value if origin else None,
        branch=branch.value if branch else None,
        date_from=start,
        date_to=end,
    )
    return [_record(record) for record in records]


@router.get("/summary", response_model=IncidentSummary)
def incident_summary(
    db: Annotated[IncidentDatabase, Depends(get_incident_database)],
) -> IncidentSummary:
    return IncidentSummary.model_validate(db.summary())


@router.get("/{incident_id}", response_model=IncidentRecord)
def get_incident(
    incident_id: str,
    db: Annotated[IncidentDatabase, Depends(get_incident_database)],
) -> IncidentRecord:
    record = db.get(incident_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return _record(record)


@router.patch("/{incident_id}/status", response_model=IncidentRecord)
def update_incident_status(
    incident_id: str,
    payload: IncidentStatusUpdate,
    db: Annotated[IncidentDatabase, Depends(get_incident_database)],
) -> IncidentRecord:
    current = db.get(incident_id)
    if current is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    allowed = {
        "open": {"in_progress", "discarded"},
        "in_progress": {"resolved", "discarded"},
    }
    target = payload.status.value
    if target not in allowed.get(current["status"], set()):
        raise HTTPException(status_code=400, detail="Invalid incident status transition")
    resolved_at = datetime.now(timezone.utc).isoformat() if target == IncidentStatus.RESOLVED.value else None
    updated = db.update_status(int(current["id"]), target, resolved_at=resolved_at)
    if updated is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return _record(updated)
