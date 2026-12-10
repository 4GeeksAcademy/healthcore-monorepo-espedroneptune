"""TinyDB persistence for operational incidents and historical import keys."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any

from tinydb import Query, TinyDB

DB_PATH = Path(__file__).parents[1] / "incidents_db.json"
UK_BRANCHES = {"london_city", "london_west", "manchester_central"}


class IncidentDatabase:
    """Store incidents and source identifiers in independent TinyDB tables."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db = TinyDB(str(db_path))
        self.incidents = self.db.table("incidents")
        self.imported_sources = self.db.table("incident_imports")
        self._lock = RLock()

    def create(self, fields: dict[str, Any], source_id: str | None = None) -> dict[str, Any]:
        """Insert an incident (and optional import key) as one serialized operation."""
        with self._lock:
            if source_id and self.has_imported_source(source_id):
                existing = self.get_by_imported_source(source_id)
                if existing is not None:
                    return existing
            document_id = self.incidents.insert(dict(fields))
            record = self.get(document_id)
            if source_id:
                self.imported_sources.insert({"source_id": source_id, "incident_id": document_id})
            return record  # type: ignore[return-value]

    def get(self, incident_id: int | str) -> dict[str, Any] | None:
        try:
            doc = self.incidents.get(doc_id=int(incident_id))
        except (ValueError, TypeError):
            return None
        return self._with_id(doc) if doc is not None else None

    def list(
        self,
        *,
        status: str | None = None,
        category: str | None = None,
        origin: str | None = None,
        branch: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[dict[str, Any]]:
        records = [self._with_id(doc) for doc in self.incidents.all()]
        if status:
            records = [item for item in records if item.get("status") == status]
        if category:
            records = [item for item in records if item.get("category") == category]
        if origin:
            records = [item for item in records if item.get("origin") == origin]
        if branch:
            records = [item for item in records if item.get("branch") == branch]
        if date_from:
            records = [item for item in records if self._parse_datetime(item["created_at"]) >= date_from]
        if date_to:
            records = [item for item in records if self._parse_datetime(item["created_at"]) <= date_to]
        return sorted(records, key=lambda item: (item["created_at"], item["id"]), reverse=True)

    def update_status(
        self, incident_id: int, status: str, resolved_at: str | None = None
    ) -> dict[str, Any] | None:
        if self.incidents.get(doc_id=incident_id) is None:
            return None
        changes: dict[str, Any] = {
            "status": status,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        if resolved_at is not None:
            changes["resolved_at"] = resolved_at
        self.incidents.update(
            changes,
            doc_ids=[incident_id],
        )
        return self.get(incident_id)

    def has_imported_source(self, source_id: str) -> bool:
        source = Query()
        return self.imported_sources.contains(source.source_id == source_id)

    def has_historical_record(self, title: str, created_at: str) -> bool:
        """Fallback duplicate check for CSVs that have no incident_id column."""
        incident = Query()
        return self.incidents.contains(
            (incident.title == title) & (incident.created_at == created_at)
        )

    def get_by_imported_source(self, source_id: str) -> dict[str, Any] | None:
        source = Query()
        marker = self.imported_sources.get(source.source_id == source_id)
        return self.get(marker["incident_id"]) if marker else None

    def mark_imported_source(self, source_id: str, incident_id: int | None = None) -> None:
        """Persist source key; legacy two-step callers may mark by latest record."""
        if self.has_imported_source(source_id):
            return
        records = self.incidents.all()
        if incident_id is None:
            if not records:
                return
            incident_id = records[-1].doc_id
        self.imported_sources.insert({"source_id": source_id, "incident_id": incident_id})

    def summary(self) -> dict[str, Any]:
        records = self.incidents.all()
        dimensions = ("status", "category", "origin", "branch")
        countries = {"USA": {"total_incidents": 0, "open_incidents": 0},
                     "UK": {"total_incidents": 0, "open_incidents": 0}}
        for record in records:
            country = "UK" if record.get("branch") in UK_BRANCHES else "USA"
            countries[country]["total_incidents"] += 1
            if record.get("status") == "open":
                countries[country]["open_incidents"] += 1
        return {
            "total_incidents": len(records),
            **{
                f"by_{dimension}": self._count(records, dimension)
                for dimension in dimensions
            },
            "by_country": countries,
        }

    @staticmethod
    def _count(records: list[Any], field: str) -> dict[str, int]:
        counts: dict[str, int] = {}
        for record in records:
            value = str(record.get(field, ""))
            counts[value] = counts.get(value, 0) + 1
        return dict(sorted(counts.items()))

    @staticmethod
    def _parse_datetime(value: str) -> datetime:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed

    @staticmethod
    def _with_id(document: Any) -> dict[str, Any]:
        result = dict(document)
        result["id"] = str(document.doc_id)
        result.setdefault("resolved_at", None)
        result["resolution_duration_seconds"] = IncidentDatabase._resolution_duration(result)
        return result

    @staticmethod
    def _resolution_duration(record: dict[str, Any]) -> float | None:
        resolved_at = record.get("resolved_at")
        if not resolved_at:
            return None
        try:
            created = IncidentDatabase._parse_datetime(record["created_at"])
            resolved = IncidentDatabase._parse_datetime(resolved_at)
        except (KeyError, TypeError, ValueError):
            return None
        return max(0.0, (resolved - created).total_seconds())

    def close(self) -> None:
        self.db.close()


_database: IncidentDatabase | None = None


def get_database() -> IncidentDatabase:
    global _database
    if _database is None:
        _database = IncidentDatabase()
    return _database


def close_database() -> None:
    global _database
    if _database is not None:
        _database.close()
        _database = None
