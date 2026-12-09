"""Synthetic-only tests for the aggregate incident analyzer and API."""

from __future__ import annotations

import csv
import io

import pytest
from fastapi.testclient import TestClient

from services.api.incident_analysis import IncidentCsvError, analyze_text, write_export
from services.api.main import SESSION_COOKIE, SESSION_RESULTS, app

HEADER = "incident_id,date,clinic_id,country,category,description,status,patient_id,satisfaction_score\n"


def row(index: int, *, clinic: str = "US-TX-01", country: str = "US", category: str = "APPOINTMENT", description: str = "Example report", status: str = "OPEN", patient: str | None = None, score: str = "") -> str:
    patient = patient if patient is not None else f"PAT-{index:06d}"
    return f"HC-{index:06d},2026-01-01,{clinic},{country},{category},{description},{status},{patient},{score}\n"


def test_aggregates_only_valid_records_and_closed_scores():
    text = HEADER + row(1, status="CLOSED", score="5") + row(2, status="CLOSED", score="3") + row(3, clinic="NOPE", status="CLOSED", score="2")
    result = analyze_text(text)
    assert (result.total_records, result.valid_records, result.invalid_records) == (3, 2, 1)
    assert result.invalid_reasons == {"invalid_clinic_id": 1}
    assert result.by_category == {"APPOINTMENT": 2}
    assert result.by_status == {"CLOSED": 2}
    assert result.by_country == {"US": 2}
    assert result.satisfaction_distribution == {1: 0, 2: 0, 3: 1, 4: 0, 5: 1}
    assert result.average_satisfaction == 4.0
    assert "PAT-" not in repr(result.to_dict())


def test_optional_score_column_and_closed_without_score():
    text = "incident_id,date,clinic_id,country,category,description,status,patient_id\n"
    text += "HC-000001,2026-01-01,US-TX-01,US,APPOINTMENT,Example report,CLOSED,PAT-000001\n"
    result = analyze_text(text)
    assert result.invalid_reasons == {"closed_without_score": 1}
    assert result.closed_cases == 0


def test_validation_reason_counts_and_invalid_rows_excluded():
    text = HEADER + row(1, clinic="invalid", country="US") + row(2, clinic="UK-LON-01", country="US") + row(3, category="WRONG") + row(4, description="bad") + row(5, patient="PAT-秘密!!") + row(6, status="CLOSED", score="") + row(7, status="OPEN", score="9")
    result = analyze_text(text)
    assert result.total_records == 7
    assert result.valid_records == 0
    assert result.invalid_reasons == {
        "invalid_clinic_id": 1,
        "country_clinic_mismatch": 1,
        "invalid_category": 1,
        "invalid_description": 1,
        "invalid_patient_id": 1,
        "closed_without_score": 1,
        "score_out_of_range": 1,
    }
    assert "PAT-秘密!!" not in repr(result.to_dict())


def test_missing_headers_and_malformed_csv_are_rejected():
    with pytest.raises(IncidentCsvError, match="missing required columns"):
        analyze_text("incident_id,date\n")
    with pytest.raises(IncidentCsvError):
        analyze_text(HEADER + '"unterminated\n')
    with pytest.raises(IncidentCsvError, match="more fields"):
        analyze_text(HEADER + row(1).rstrip() + ",extra\n")


def test_empty_header_only_and_blank_lines():
    assert analyze_text(HEADER).total_records == 0
    assert analyze_text(HEADER + "\n\n").total_records == 0
    with pytest.raises(IncidentCsvError):
        analyze_text("")


def test_non_integer_satisfaction_score_is_invalid():
    result = analyze_text(HEADER + row(1, status="CLOSED", score="3.5"))
    assert result.invalid_records == 1
    assert result.invalid_reasons == {"score_out_of_range": 1}


def test_export_contains_aggregates_not_patient_values():
    analysis = analyze_text(HEADER + row(1, status="CLOSED", score="4", patient="PAT-ABC123"))
    output = io.StringIO(newline="")
    write_export(analysis, output)
    output.seek(0)
    rows = list(csv.DictReader(output))
    assert rows[0] == {"metric": "total_records", "value": "1", "percentage": ""}
    assert "PAT-ABC123" not in output.getvalue()
    assert set(rows[0]) == {"metric", "value", "percentage"}


def test_api_session_isolation_export_and_no_phi():
    SESSION_RESULTS.clear()
    client_a, client_b = TestClient(app), TestClient(app)
    response_a = client_a.post("/api/incidents/analyze", files={"file": ("synthetic.csv", (HEADER + row(1, status="CLOSED", score="4", patient="PAT-ABC123")).encode(), "text/csv")})
    assert response_a.status_code == 200
    assert response_a.cookies.get(SESSION_COOKIE)
    assert "PAT-ABC123" not in response_a.text
    export_a = client_a.get("/api/incidents/results/export")
    assert export_a.status_code == 200
    assert "PAT-ABC123" not in export_a.text
    assert client_b.get("/api/incidents/results/export").status_code == 404
    bad = client_a.post("/api/incidents/analyze", files={"file": ("raw.csv", (HEADER + row(2, patient="PAT-秘密!!")).encode(), "text/csv")})
    assert bad.status_code == 200
    assert "PAT-秘密!!" not in bad.text
    assert client_a.get("/api/incidents/results/export").status_code == 200


def test_api_rejects_invalid_uploads_without_echoing_filename():
    client = TestClient(app)
    assert client.post("/api/incidents/analyze", files={"file": ("file.txt", b"x", "text/plain")}).status_code == 400
    assert client.post("/api/incidents/analyze", files={"file": ("empty.csv", b"", "text/csv")}).status_code == 400
    response = client.post("/api/incidents/analyze", files={"file": ("synthetic.csv", b"not,a,schema\n", "text/csv")})
    assert response.status_code == 400
    assert "not,a,schema" not in response.text


def test_expired_sessions_are_pruned():
    from services.api.main import SESSION_TTL_SECONDS, prune_expired_sessions

    SESSION_RESULTS["expired-test"] = (100.0, {"total_records": 0})
    prune_expired_sessions(now=100.0 + SESSION_TTL_SECONDS + 1)
    assert "expired-test" not in SESSION_RESULTS
