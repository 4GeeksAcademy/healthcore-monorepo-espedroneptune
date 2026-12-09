"""CSV validation and aggregate analysis for HealthCore incident reports.

Only aggregate metrics leave this module. Patient IDs and descriptions are used
only for validation and are never copied into results or error messages.
"""

from __future__ import annotations

import csv
import io
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from typing import TextIO

CLINIC_COUNTRIES = {
    "US-TX-01": "US", "US-TX-02": "US", "US-TX-03": "US",
    "US-FL-01": "US", "US-FL-02": "US", "US-FL-03": "US",
    "US-GA-01": "US", "US-GA-02": "US", "US-GA-03": "US",
    "UK-LON-01": "UK", "UK-LON-02": "UK", "UK-MAN-01": "UK",
}
CATEGORIES = ("APPOINTMENT", "BILLING", "CLINICAL_CARE", "ACCESSIBILITY", "ADMINISTRATIVE")
STATUSES = ("OPEN", "CLOSED", "DISCARDED")
REASON_LABELS = {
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
REQUIRED_COLUMNS = {
    "incident_id", "date", "clinic_id", "country", "category", "description",
    "status", "patient_id",
}
OPTIONAL_COLUMNS = {"satisfaction_score"}
PATIENT_ID_PATTERN = re.compile(r"^PAT-[A-Za-z0-9]{6}$")
INCIDENT_ID_PATTERN = re.compile(r"^HC-[A-Za-z0-9]{6}$")
DATE_PATTERN = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


class IncidentCsvError(ValueError):
    """Raised when a CSV cannot be parsed or is missing required columns."""


@dataclass
class Analysis:
    """Aggregate-only results returned by the analyzer."""

    total_records: int
    valid_records: int
    invalid_records: int
    invalid_reasons: dict[str, int]
    by_category: dict[str, int]
    by_status: dict[str, int]
    by_country: dict[str, int]
    satisfaction_distribution: dict[int, int]
    scored_closed_cases: int
    closed_cases: int
    average_satisfaction: float | None

    def to_dict(self) -> dict[str, object]:
        return {
            "total_records": self.total_records,
            "valid_records": self.valid_records,
            "invalid_records": self.invalid_records,
            "invalid_reasons": self.invalid_reasons,
            "by_category": self.by_category,
            "by_status": self.by_status,
            "by_country": self.by_country,
            "satisfaction_distribution": {str(score): count for score, count in self.satisfaction_distribution.items()},
            "scored_closed_cases": self.scored_closed_cases,
            "closed_cases": self.closed_cases,
            "average_satisfaction": self.average_satisfaction,
        }


def _parse_score(value: str) -> int | None:
    if not value.strip():
        return None
    normalized = value.strip()
    if not re.fullmatch(r"[+-]?[0-9]+", normalized):
        return -1
    try:
        return int(normalized)
    except ValueError:
        return -1


def analyze_stream(stream: TextIO) -> Analysis:
    """Validate a CSV stream and compute metrics using valid records only."""
    try:
        reader = csv.DictReader(stream, strict=True)
        headers = set(reader.fieldnames or [])
    except csv.Error as exc:
        raise IncidentCsvError("CSV header could not be parsed.") from exc

    missing_columns = REQUIRED_COLUMNS - OPTIONAL_COLUMNS - headers
    if missing_columns:
        # Column names are schema metadata, not row/patient data.
        raise IncidentCsvError("CSV is missing required columns: " + ", ".join(sorted(missing_columns)))

    total = valid = 0
    reason_counts: Counter[str] = Counter()
    categories: Counter[str] = Counter()
    statuses: Counter[str] = Counter()
    countries: Counter[str] = Counter()
    scores: Counter[int] = Counter()
    closed_cases = 0

    try:
        for row in reader:
            if row is None or all(value is None for value in row.values()):
                continue
            if None in row:
                raise IncidentCsvError("CSV contains a row with more fields than the header.")
            total += 1
            # Do not retain records or include values from rows in messages.
            clinic_id = (row.get("clinic_id") or "").strip()
            incident_id = (row.get("incident_id") or "").strip()
            incident_date = (row.get("date") or "").strip()
            country = (row.get("country") or "").strip()
            category = (row.get("category") or "").strip()
            description = (row.get("description") or "").strip()
            status = (row.get("status") or "").strip()
            patient_id = (row.get("patient_id") or "").strip()
            score = _parse_score(row.get("satisfaction_score") or "")

            row_errors: list[str] = []
            if not INCIDENT_ID_PATTERN.fullmatch(incident_id):
                row_errors.append("invalid_incident_id")
            if not DATE_PATTERN.fullmatch(incident_date):
                row_errors.append("invalid_date")
            else:
                try:
                    date.fromisoformat(incident_date)
                except ValueError:
                    row_errors.append("invalid_date")
            if clinic_id not in CLINIC_COUNTRIES:
                row_errors.append("invalid_clinic_id")
            elif country != CLINIC_COUNTRIES[clinic_id]:
                row_errors.append("country_clinic_mismatch")
            if category not in CATEGORIES:
                row_errors.append("invalid_category")
            if len(description) < 5:
                row_errors.append("invalid_description")
            if not PATIENT_ID_PATTERN.fullmatch(patient_id):
                row_errors.append("invalid_patient_id")
            if status not in STATUSES:
                row_errors.append("invalid_status")
            if status == "CLOSED":
                if score is None:
                    row_errors.append("closed_without_score")
            if score is not None and not 1 <= score <= 5:
                row_errors.append("score_out_of_range")

            if row_errors:
                reason_counts.update(row_errors)
                continue

            valid += 1
            categories[category] += 1
            statuses[status] += 1
            countries[country] += 1
            if status == "CLOSED" and score is not None:
                closed_cases += 1
                scores[score] += 1
    except (csv.Error, UnicodeDecodeError) as exc:
        raise IncidentCsvError("CSV data could not be parsed. Check that it is valid UTF-8 CSV.") from exc

    scored = sum(scores.values())
    average = round(sum(score * count for score, count in scores.items()) / scored, 2) if scored else None
    reason_counts_ordered = {key: reason_counts[key] for key in REASON_LABELS if reason_counts[key]}
    return Analysis(
        total_records=total,
        valid_records=valid,
        invalid_records=total - valid,
        invalid_reasons=reason_counts_ordered,
        by_category={key: categories[key] for key in CATEGORIES if categories[key]},
        by_status={key: statuses[key] for key in STATUSES if statuses[key]},
        by_country={key: countries[key] for key in ("US", "UK") if countries[key]},
        satisfaction_distribution={score: scores[score] for score in range(1, 6)},
        scored_closed_cases=scored,
        closed_cases=closed_cases,
        average_satisfaction=average,
    )


def analyze_text(text: str) -> Analysis:
    """Analyze CSV text; used by API and tests without persisting input data."""
    return analyze_stream(io.StringIO(text, newline=""))


def export_rows(analysis: Analysis) -> list[dict[str, str]]:
    """Convert aggregates to simple CSV rows (no row-level data)."""
    rows: list[dict[str, str]] = []

    def add(metric: str, value: object, denominator: int | None = None) -> None:
        percentage = ""
        if denominator is not None:
            percentage = f"{(float(value) / denominator * 100):.1f}" if denominator else "0.0"
        rows.append({"metric": metric, "value": str(value), "percentage": percentage})

    add("total_records", analysis.total_records)
    add("valid_records", analysis.valid_records, analysis.total_records)
    add("invalid_records", analysis.invalid_records, analysis.total_records)
    for code, count in analysis.by_category.items():
        add(f"category_{code}", count, analysis.valid_records)
    for code, count in analysis.by_status.items():
        add(f"status_{code}", count, analysis.valid_records)
    for code, count in analysis.by_country.items():
        add(f"country_{code}", count, analysis.valid_records)
    for key, count in analysis.invalid_reasons.items():
        add(f"invalid_reason_{key}", count, analysis.total_records)
    add("closed_cases", analysis.closed_cases, analysis.valid_records)
    add("scored_closed_cases", analysis.scored_closed_cases, analysis.closed_cases)
    if analysis.average_satisfaction is not None:
        add("average_satisfaction", f"{analysis.average_satisfaction:.2f}")
    for score, count in analysis.satisfaction_distribution.items():
        add(f"satisfaction_score_{score}", count, analysis.scored_closed_cases)
    return rows


def write_export(analysis: Analysis, destination: TextIO) -> None:
    writer = csv.DictWriter(destination, fieldnames=("metric", "value", "percentage"))
    writer.writeheader()
    writer.writerows(export_rows(analysis))
