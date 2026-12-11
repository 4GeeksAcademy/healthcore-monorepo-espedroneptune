"""Reusable validation rules for historical HealthCore incident CSV rows.

This module deliberately returns only validation codes; it never includes
patient identifiers or free-text values in errors.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Mapping

CLINIC_COUNTRIES: dict[str, str] = {
    "US-TX-01": "US", "US-TX-02": "US", "US-TX-03": "US",
    "US-FL-01": "US", "US-FL-02": "US", "US-FL-03": "US",
    "US-GA-01": "US", "US-GA-02": "US", "US-GA-03": "US",
    "UK-LON-01": "UK", "UK-LON-02": "UK", "UK-MAN-01": "UK",
}
HISTORICAL_CATEGORIES = ("APPOINTMENT", "BILLING", "CLINICAL_CARE", "ACCESSIBILITY", "ADMINISTRATIVE")
HISTORICAL_STATUSES = ("OPEN", "CLOSED", "DISCARDED")
REQUIRED_COLUMNS = {
    "date", "clinic_id", "country", "category", "description",
    "status", "patient_id",
}
OPTIONAL_COLUMNS = {"satisfaction_score"}
REASON_LABELS = {
    "malformed_column_count": "Malformed CSV column count",
    "invalid_incident_id": "Invalid or missing incident_id",
    "invalid_date": "Invalid or missing date",
    "invalid_clinic_id": "Invalid or missing clinic_id",
    "country_clinic_mismatch": "Country/clinic mismatch",
    "invalid_category": "Invalid or missing category",
    "invalid_description": "Empty or too-short description",
    "invalid_patient_id": "Missing or invalid patient_id",
    "invalid_status": "Invalid or missing status",
    "closed_without_score": "Closed case, no score",
    "score_out_of_range": "Satisfaction score out of range",
}
PATIENT_ID_PATTERN = re.compile(r"^PAT-[A-Za-z0-9]{6}$")
INCIDENT_ID_PATTERN = re.compile(r"^HC-[A-Za-z0-9]{6}$")
DATE_PATTERN = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


def parse_score(value: str) -> int | None:
    """Parse the analyzer's optional integer satisfaction score."""
    normalized = value.strip()
    if not normalized:
        return None
    if not re.fullmatch(r"[+-]?[0-9]+", normalized):
        return -1
    try:
        return int(normalized)
    except ValueError:
        return -1


def validate_historical_row(row: Mapping[str, str | None]) -> list[str]:
    """Return analyzer-compatible validation codes for one CSV row."""
    clinic_id = (row.get("clinic_id") or "").strip()
    incident_id = (row.get("incident_id") or "").strip()
    incident_date = (row.get("date") or "").strip()
    country = (row.get("country") or "").strip()
    category = (row.get("category") or "").strip()
    description = (row.get("description") or "").strip()
    status = (row.get("status") or "").strip()
    patient_id = (row.get("patient_id") or "").strip()
    score = parse_score(row.get("satisfaction_score") or "")

    errors: list[str] = []
    if "incident_id" in row and not INCIDENT_ID_PATTERN.fullmatch(incident_id):
        errors.append("invalid_incident_id")
    if not DATE_PATTERN.fullmatch(incident_date):
        errors.append("invalid_date")
    else:
        try:
            date.fromisoformat(incident_date)
        except ValueError:
            errors.append("invalid_date")
    if clinic_id not in CLINIC_COUNTRIES:
        errors.append("invalid_clinic_id")
    elif country != CLINIC_COUNTRIES[clinic_id]:
        errors.append("country_clinic_mismatch")
    if category not in HISTORICAL_CATEGORIES:
        errors.append("invalid_category")
    if len(description) < 5:
        errors.append("invalid_description")
    if not PATIENT_ID_PATTERN.fullmatch(patient_id):
        errors.append("invalid_patient_id")
    if status not in HISTORICAL_STATUSES:
        errors.append("invalid_status")
    if status == "CLOSED" and score is None:
        errors.append("closed_without_score")
    if score is not None and not 1 <= score <= 5:
        errors.append("score_out_of_range")
    return errors
