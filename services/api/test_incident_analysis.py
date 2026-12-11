"""Synthetic-only tests for the aggregate incident analyzer and API."""

from __future__ import annotations

import csv
import io
import sys

import pytest
from fastapi.testclient import TestClient

from services.api.incident_analysis import IncidentCsvError, analyze_text, write_export
from services.api.main import USER_RESULTS, app
from services.healthcore_api.auth_dependencies import get_auth_database
from services.healthcore_api.config import get_settings
from services.healthcore_api.database.auth import AuthDatabase
from services.healthcore_api.main import app as auth_app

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


def test_short_csv_row_is_counted_as_invalid_without_echoing_values():
    result = analyze_text(HEADER + "HC-ABC123,2026-01-01,US-TX-01,US,APPOINTMENT,Synthetic report,OPEN,PAT-ABC123\n")
    assert result.total_records == 1
    assert result.valid_records == 0
    assert result.invalid_reasons == {"malformed_column_count": 1}
    assert "PAT-ABC123" not in repr(result.to_dict())


def test_analyzer_cli_failure_uses_safe_stderr_and_nonzero_exit(tmp_path, monkeypatch, capsys):
    from scripts import analyze

    synthetic_patient_path = tmp_path / "PAT-ABC123-private.csv"
    monkeypatch.setattr(sys, "argv", ["analyze.py", str(synthetic_patient_path)])
    assert analyze.main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("Could not analyze CSV.")
    assert str(synthetic_patient_path) not in captured.err
    assert "PAT-ABC123" not in captured.err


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


@pytest.fixture
def incident_clients(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "incident-test-secret-key-long-enough")
    get_settings.cache_clear()
    database = AuthDatabase(tmp_path / "incident-auth.json")
    app.dependency_overrides[get_auth_database] = lambda: database
    auth_app.dependency_overrides[get_auth_database] = lambda: database
    USER_RESULTS.clear()
    client = TestClient(app)
    auth_client = TestClient(auth_app)
    registered = auth_client.post("/users", json={"email": "incident@example.com", "password": "a-secure-password"})
    assert registered.status_code == 201, registered.text
    auth_client.post("/users", json={"email": "other@example.com", "password": "a-secure-password"})
    login = auth_client.post("/auth/login", json={"email": "incident@example.com", "password": "a-secure-password"})
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    other_login = auth_client.post("/auth/login", json={"email": "other@example.com", "password": "a-secure-password"})
    assert other_login.status_code == 200, other_login.text
    headers = {"Authorization": f"Bearer {token}"}
    other_headers = {"Authorization": f"Bearer {other_login.json()['access_token']}"}
    try:
        yield client, headers, other_headers
    finally:
        app.dependency_overrides.clear()
        auth_app.dependency_overrides.clear()
        database.close()
        USER_RESULTS.clear()
        get_settings.cache_clear()


def test_incident_routes_require_jwt_and_scope_results(incident_clients):
    client, headers, other_headers = incident_clients
    files = {"file": ("synthetic.csv", (HEADER + row(1, status="CLOSED", score="4", patient="PAT-ABC123")).encode(), "text/csv")}
    assert client.post("/api/incidents/analyze", files=files).status_code == 401
    response_a = client.post("/api/incidents/analyze", files=files, headers=headers)
    assert response_a.status_code == 200
    assert "PAT-ABC123" not in response_a.text
    export_a = client.get("/api/incidents/results/export", headers=headers)
    assert export_a.status_code == 200
    assert "PAT-ABC123" not in export_a.text
    assert client.get("/api/incidents/results/export", headers=other_headers).status_code == 404
    bad = client.post("/api/incidents/analyze", files={"file": ("raw.csv", (HEADER + row(2, patient="PAT-秘密!!")).encode(), "text/csv")}, headers=headers)
    assert bad.status_code == 200
    assert "PAT-秘密!!" not in bad.text
    assert client.get("/api/incidents/results/export", headers=headers).status_code == 200


def test_api_rejects_invalid_uploads_without_echoing_filename(incident_clients):
    client, headers, _ = incident_clients
    assert client.post("/api/incidents/analyze", files={"file": ("file.txt", b"x", "text/plain")}, headers=headers).status_code == 400
    assert client.post("/api/incidents/analyze", files={"file": ("empty.csv", b"", "text/csv")}, headers=headers).status_code == 400
    response = client.post("/api/incidents/analyze", files={"file": ("synthetic.csv", b"not,a,schema\n", "text/csv")}, headers=headers)
    assert response.status_code == 400
    assert "not,a,schema" not in response.text


def test_expired_sessions_are_pruned():
    from services.api.main import SESSION_TTL_SECONDS, prune_expired_sessions

    USER_RESULTS[12345] = (100.0, {"total_records": 0})
    prune_expired_sessions(now=100.0 + SESSION_TTL_SECONDS + 1)
    assert 12345 not in USER_RESULTS
