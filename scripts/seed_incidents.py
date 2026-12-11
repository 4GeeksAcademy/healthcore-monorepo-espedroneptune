"""Seed historical HealthCore incidents into the shared TinyDB store.

Run from the repository root with ``python scripts/seed_incidents.py``. The
CSV is treated as private source data: only safe row numbers and reason codes
are written to the console.
"""

from __future__ import annotations

import csv
import sys
from collections import Counter
from datetime import datetime, time, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from packages.shared.incident_validation import (  # noqa: E402
    REQUIRED_COLUMNS,
    OPTIONAL_COLUMNS,
    validate_historical_row,
)
from services.healthcore_api.database.incidents import IncidentDatabase  # noqa: E402

CSV_PATH = ROOT / "incidents-healthcore.csv"
CATEGORY_MAP = {
    "APPOINTMENT": "patient_experience",
    "BILLING": "billing_error",
    "CLINICAL_CARE": "patient_experience",
    "ACCESSIBILITY": "patient_experience",
    "ADMINISTRATIVE": "other",
}
STATUS_MAP = {"OPEN": "open", "CLOSED": "resolved", "DISCARDED": "discarded"}
BRANCH_MAP = {
    "US-TX-01": "central",
    "US-TX-02": "austin_north",
    "US-TX-03": "houston_med_center",
    "US-FL-01": "miami_brickell",
    "US-FL-02": "orlando_east",
    "US-FL-03": "tampa_bay",
    "US-GA-01": "atlanta_midtown",
    "US-GA-02": "atlanta_midtown",
    "US-GA-03": "savannah",
    "UK-LON-01": "london_city",
    "UK-LON-02": "london_west",
    "UK-MAN-01": "manchester_central",
}
EXPECTED_STATUS = {"open": 28, "resolved": 52, "discarded": 14}
EXPECTED_CATEGORY = {"patient_experience": 61, "billing_error": 20, "other": 13}
EXPECTED_BRANCH = {
    "manchester_central": 15,
    "atlanta_midtown": 12,
    "savannah": 10,
    "austin_north": 9,
    "london_west": 9,
    "london_city": 9,
    "miami_brickell": 8,
    "tampa_bay": 7,
    "central": 7,
    "houston_med_center": 4,
    "orlando_east": 4,
}


def historical_incident(row: dict[str, str | None]) -> dict[str, Any]:
    """Transform a validated historical CSV row into manager model fields."""
    description = row.get("description") or ""
    parsed = datetime.combine(
        datetime.strptime((row.get("date") or "").strip(), "%Y-%m-%d").date(),
        time.min,
        tzinfo=timezone.utc,
    )
    return {
        "title": description[:120].strip(),
        "description": description,
        "category": CATEGORY_MAP[(row.get("category") or "").strip()],
        "status": STATUS_MAP[(row.get("status") or "").strip()],
        "origin": "customer",
        "branch": BRANCH_MAP.get((row.get("clinic_id") or "").strip(), "central"),
        "created_at": parsed.isoformat(),
        "updated_at": parsed.isoformat(),
    }


def report_metric_comparison(db: IncidentDatabase) -> bool:
    """Print and return whether database status/category/branch counts match."""
    summary = db.summary()
    comparisons = (
        ("status", summary["by_status"], EXPECTED_STATUS),
        ("category", summary["by_category"], EXPECTED_CATEGORY),
        ("branch", summary["by_branch"], EXPECTED_BRANCH),
    )
    matched = True
    for label, actual, expected in comparisons:
        ok = actual == expected
        matched = matched and ok
        print(f"Expected {label} metrics {'MATCH' if ok else 'DO NOT MATCH'}.")
        if not ok:
            print(f"  Expected: {expected}")
            print(f"  Actual:   {actual}")
    return matched


def seed(path: Path = CSV_PATH, db: IncidentDatabase | None = None) -> dict[str, int]:
    """Validate, transform, and idempotently insert rows from a CSV file."""
    owns_database = db is None
    database = db or IncidentDatabase()
    counts = Counter(total_processed=0, valid=0, invalid=0, inserted=0, duplicate=0)
    invalid_reasons: Counter[str] = Counter()
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source, strict=True)
            headers = set(reader.fieldnames or [])
            missing = REQUIRED_COLUMNS - OPTIONAL_COLUMNS - headers
            if missing:
                raise ValueError("CSV is missing required columns: " + ", ".join(sorted(missing)))
            for line_number, row in enumerate(reader, start=2):
                if row is None or all(value is None for value in row.values()):
                    continue
                if None in row:
                    counts["invalid"] += 1
                    counts["total_processed"] += 1
                    invalid_reasons["malformed_column_count"] += 1
                    print(f"Skipped CSV row {line_number}: malformed_column_count")
                    continue
                if any(value is None for value in row.values()):
                    counts["invalid"] += 1
                    counts["total_processed"] += 1
                    invalid_reasons["malformed_column_count"] += 1
                    print(f"Skipped CSV row {line_number}: malformed_column_count")
                    continue
                counts["total_processed"] += 1
                validation_errors = validate_historical_row(row)
                title = ((row.get("description") or "")[:120]).strip()
                if not title:
                    validation_errors.append("empty_transformed_title")
                if validation_errors:
                    counts["invalid"] += 1
                    invalid_reasons.update(validation_errors)
                    print(f"Skipped CSV row {line_number}: {', '.join(validation_errors)}")
                    continue
                counts["valid"] += 1
                transformed = historical_incident(row)
                source_id = (row.get("incident_id") or "").strip()
                transformed_key = (transformed["title"], transformed["created_at"])
                if (source_id and database.has_imported_source(source_id)) or (
                    not source_id and database.has_historical_record(*transformed_key)
                ):
                    counts["duplicate"] += 1
                    continue
                database.create(transformed, source_id=source_id or None)
                counts["inserted"] += 1
    except (csv.Error, UnicodeError) as exc:
        if owns_database:
            database.close()
        raise ValueError("Historical CSV could not be parsed. Check that it is valid UTF-8 CSV.") from exc
    except Exception:
        if owns_database:
            database.close()
        raise

    print("\nHistorical incident seed report")
    for key in ("total_processed", "valid", "invalid", "inserted", "duplicate"):
        print(f"{key.replace('_', ' ').title()}: {counts[key]}")
    if invalid_reasons:
        print("Invalid reason totals:")
        for reason, count in sorted(invalid_reasons.items()):
            print(f"  {reason}: {count}")
    try:
        matched = report_metric_comparison(database)
        counts["metrics_match"] = int(matched)
    finally:
        if owns_database:
            database.close()
    return dict(counts)


def main() -> int:
    try:
        result = seed(path=CSV_PATH)
    except Exception:
        # Never echo exception details: they can contain a filesystem path or row data.
        print("Could not seed historical incidents. Check that the CSV is readable and valid.", file=sys.stderr)
        return 1
    return 0 if result.get("metrics_match", 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
