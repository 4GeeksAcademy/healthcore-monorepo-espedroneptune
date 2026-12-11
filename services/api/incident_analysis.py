"""CSV validation and aggregate analysis for HealthCore incident reports.

Only aggregate metrics leave this module. Patient IDs and descriptions are used
only for validation and are never copied into results or error messages.
"""

from __future__ import annotations

import csv
import io
from collections import Counter
from dataclasses import dataclass
from typing import TextIO

from packages.shared.incident_validation import (
    HISTORICAL_CATEGORIES as CATEGORIES,
    HISTORICAL_STATUSES as STATUSES,
    REASON_LABELS,
    REQUIRED_COLUMNS,
    OPTIONAL_COLUMNS,
    parse_score,
    validate_historical_row,
)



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


def analyze_stream(stream: TextIO) -> Analysis:
    """Validate a CSV stream and compute metrics using valid records only."""
    try:
        reader = csv.DictReader(stream, strict=True)
        headers = set(reader.fieldnames or [])
    except (csv.Error, UnicodeDecodeError) as exc:
        raise IncidentCsvError("CSV header could not be parsed as valid UTF-8 CSV.") from exc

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
            if any(value is None for value in row.values()):
                reason_counts["malformed_column_count"] += 1
                continue
            # Do not retain records or include values from rows in messages.
            row_errors = validate_historical_row(row)
            category = (row.get("category") or "").strip()
            status = (row.get("status") or "").strip()
            country = (row.get("country") or "").strip()
            score = parse_score(row.get("satisfaction_score") or "")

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
