"""Synthetic-only API and persistence tests for the incident manager."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import sys

import pytest
from fastapi.testclient import TestClient

from packages.shared.incident_validation import validate_historical_row
from scripts.seed_incidents import historical_incident, seed
from services.healthcore_api.auth_dependencies import get_auth_database
from services.healthcore_api.config import get_settings
from services.healthcore_api.database.auth import AuthDatabase
from services.healthcore_api.database.incidents import IncidentDatabase
from services.healthcore_api.main import app
from services.api.main import USER_RESULTS

from services.healthcore_api.routers.incidents import get_incident_database


def _historical_row(**overrides):
    row = {
        "incident_id": "HC-ABC123",
        "date": "2026-01-02",
        "clinic_id": "US-TX-01",
        "country": "US",
        "category": "APPOINTMENT",
        "description": "  Synthetic description with context  ",
        "status": "OPEN",
        "patient_id": "PAT-ABC123",
        "satisfaction_score": "",
    }
    row.update(overrides)
    return row


@pytest.fixture
def incident_client(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-only-incident-secret-key")
    get_settings.cache_clear()
    auth_db = AuthDatabase(tmp_path / "auth.json")
    incidents_db = IncidentDatabase(tmp_path / "incidents.json")
    app.dependency_overrides[get_auth_database] = lambda: auth_db
    app.dependency_overrides[get_incident_database] = lambda: incidents_db
    auth_client = TestClient(app)
    response = auth_client.post("/users", json={"email": "ops@example.com", "password": "secure-test-password"})
    assert response.status_code == 201, response.text
    token_response = auth_client.post("/auth/login", json={"email": "ops@example.com", "password": "secure-test-password"})
    assert token_response.status_code == 200, token_response.text
    client = TestClient(app)
    try:
        yield client, {"Authorization": f"Bearer {token_response.json()['access_token']}"}, incidents_db
    finally:
        app.dependency_overrides.clear()
        auth_db.close()
        incidents_db.close()
        USER_RESULTS.clear()
        get_settings.cache_clear()


def test_incident_endpoints_auth_create_filter_summary_and_status(incident_client):
    client, headers, _ = incident_client
    assert client.get("/api/incidents").status_code == 401
    payload = {
        "title": "Billing integration failure",
        "description": "The billing integration returned an error for synthetic records.",
        "category": "it_system",
        "origin": "internal",
        "branch": "central",
    }
    created = client.post("/api/incidents", json=payload, headers=headers)
    assert created.status_code == 201, created.text
    record = created.json()
    assert record["status"] == "open"
    assert record["description"] == payload["description"]
    assert record["created_at"] == record["updated_at"]

    summary = client.get("/api/incidents/summary", headers=headers).json()
    assert summary == {
        "total_incidents": 1,
        "by_status": {"open": 1},
        "by_category": {"it_system": 1},
        "by_origin": {"internal": 1},
        "by_branch": {"central": 1},
        "by_country": {
            "USA": {"total_incidents": 1, "open_incidents": 1},
            "UK": {"total_incidents": 0, "open_incidents": 0},
        },
    }
    assert len(client.get("/api/incidents?category=it_system", headers=headers).json()) == 1
    assert client.get("/api/incidents?category=not-a-category", headers=headers).status_code == 400

    in_progress = client.patch(f"/api/incidents/{record['id']}/status", json={"status": "in_progress"}, headers=headers)
    assert in_progress.status_code == 200
    assert in_progress.json()["status"] == "in_progress"
    resolved = client.patch(f"/api/incidents/{record['id']}/status", json={"status": "resolved"}, headers=headers)
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"
    assert resolved.json()["resolved_at"] is not None
    assert resolved.json()["resolution_duration_seconds"] >= 0
    assert client.patch(f"/api/incidents/{record['id']}/status", json={"status": "open"}, headers=headers).status_code == 400


def test_incident_validation_contract_and_safe_error_messages(incident_client):
    client, headers, _ = incident_client
    response = client.post("/api/incidents", json={
        "title": "   ", "description": "  ", "category": "invalid", "origin": "internal", "branch": "central",
    }, headers=headers)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "body" not in response.json()["error"]["details"]["field"]
    assert "PAT-" not in response.text

    too_long = client.post("/api/incidents", json={
        "title": "x" * 121, "description": "Synthetic description", "category": "other", "origin": "internal", "branch": "central",
    }, headers=headers)
    assert too_long.status_code == 400


def test_status_transitions_and_missing_detail(incident_client):
    client, headers, _ = incident_client
    payload = {"title": "Equipment issue", "description": "Synthetic equipment fault", "category": "clinical_equipment", "origin": "branch", "branch": "savannah"}
    record = client.post("/api/incidents", json=payload, headers=headers).json()
    assert client.patch(f"/api/incidents/{record['id']}/status", json={"status": "resolved"}, headers=headers).status_code == 400
    discarded = client.patch(f"/api/incidents/{record['id']}/status", json={"status": "discarded"}, headers=headers)
    assert discarded.status_code == 200
    assert client.patch(f"/api/incidents/{record['id']}/status", json={"status": "in_progress"}, headers=headers).status_code == 400
    assert client.get("/api/incidents/999", headers=headers).status_code == 404
    assert client.get("/api/incidents?date_from=2026-03-01&date_to=2026-02-01", headers=headers).status_code == 400


def test_country_summary_uses_uk_branch_allowlist_and_counts_open(incident_client):
    client, headers, _ = incident_client
    template = {"title": "Country summary case", "description": "Synthetic country count", "category": "other", "origin": "internal"}
    for branch, status in (("london_city", "open"), ("london_west", "in_progress"),
                           ("manchester_central", "discarded"), ("central", "open"),
                           ("austin_north", "resolved")):
        result = client.post("/api/incidents", json={**template, "title": f"{branch} case", "branch": branch}, headers=headers)
        assert result.status_code == 201, result.text
        if status != "open":
            incident_id = result.json()["id"]
            if status in ("in_progress", "resolved"):
                assert client.patch(f"/api/incidents/{incident_id}/status", json={"status": "in_progress"}, headers=headers).status_code == 200
            if status in ("resolved", "discarded"):
                assert client.patch(f"/api/incidents/{incident_id}/status", json={"status": status}, headers=headers).status_code == 200

    by_country = client.get("/api/incidents/summary", headers=headers).json()["by_country"]
    assert by_country == {
        "USA": {"total_incidents": 2, "open_incidents": 1},
        "UK": {"total_incidents": 3, "open_incidents": 1},
    }


def test_resolution_duration_and_legacy_unknown_resolution_time(incident_client):
    client, headers, db = incident_client
    record = db.create({
        "title": "Legacy resolved record", "description": "Synthetic legacy entry", "category": "other",
        "status": "resolved", "origin": "internal", "branch": "central",
        "created_at": "2020-01-01T00:00:00+00:00", "updated_at": "2020-01-02T00:00:00+00:00",
    })
    response = client.get(f"/api/incidents/{record['id']}", headers=headers)
    assert response.status_code == 200
    assert response.json()["resolved_at"] is None
    assert response.json()["resolution_duration_seconds"] is None

    created = client.post("/api/incidents", json={
        "title": "Resolution duration test", "description": "Synthetic lifecycle test",
        "category": "other", "origin": "internal", "branch": "london_city",
    }, headers=headers).json()
    assert created["resolved_at"] is None
    assert created["resolution_duration_seconds"] is None
    progressed = client.patch(f"/api/incidents/{created['id']}/status", json={"status": "in_progress"}, headers=headers).json()
    assert progressed["resolved_at"] is None
    assert progressed["resolution_duration_seconds"] is None
    resolved = client.patch(f"/api/incidents/{created['id']}/status", json={"status": "resolved"}, headers=headers).json()
    assert datetime.fromisoformat(resolved["resolved_at"]).tzinfo is not None
    assert resolved["resolution_duration_seconds"] >= 0


def test_historical_transform_validation_and_idempotent_seed(tmp_path, capsys):
    row = _historical_row()
    assert validate_historical_row(row) == []
    record = historical_incident(row)
    assert record["title"] == "Synthetic description with context"
    assert record["description"] == row["description"]
    assert record["origin"] == "customer"
    assert record["branch"] == "central"
    assert record["status"] == "open"
    assert record["created_at"] == "2026-01-02T00:00:00+00:00"
    assert record["updated_at"] == record["created_at"]

    source = tmp_path / "historical.csv"
    with source.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    db = IncidentDatabase(tmp_path / "seed.json")
    try:
        first = seed(source, db=db)
        second = seed(source, db=db)
        assert first["inserted"] == 1 and first["duplicate"] == 0
        assert second["inserted"] == 0 and second["duplicate"] == 1
        assert db.summary()["total_incidents"] == 1
    finally:
        db.close()


def test_historical_id_fallback_when_incident_id_column_missing(tmp_path):
    row = _historical_row()
    row.pop("incident_id")
    assert validate_historical_row(row) == []
    source = tmp_path / "fallback.csv"
    with source.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    db = IncidentDatabase(tmp_path / "fallback.json")
    try:
        assert seed(source, db=db)["inserted"] == 1
        assert seed(source, db=db)["duplicate"] == 1
    finally:
        db.close()


def test_seed_short_and_extra_rows_are_handled_without_exposing_synthetic_values(tmp_path, capsys):
    short_row_csv = tmp_path / "synthetic-short-row.csv"
    short_row_csv.write_text(
        "incident_id,date,clinic_id,country,category,description,status,patient_id,satisfaction_score\n"
        "HC-ABC123,2026-01-02,US-TX-01,US,APPOINTMENT,Synthetic description,OPEN,PAT-ABC123\n",
        encoding="utf-8",
    )
    db = IncidentDatabase(tmp_path / "short-row-db.json")
    try:
        counts = seed(short_row_csv, db=db)
        assert counts["invalid"] == 1
        assert counts["inserted"] == 0
        output = capsys.readouterr().out
        assert "malformed_column_count" in output
        assert "HC-ABC123" not in output
        assert "PAT-ABC123" not in output

        extra_row_csv = tmp_path / "synthetic-extra-row.csv"
        extra_row_csv.write_text(
            "incident_id,date,clinic_id,country,category,description,status,patient_id\n"
            "HC-DEF456,2026-01-02,US-TX-01,US,APPOINTMENT,Synthetic description,OPEN,PAT-DEF456,SECRET-EXTRA\n",
            encoding="utf-8",
        )
        assert seed(extra_row_csv, db=db)["invalid"] == 1
        output = capsys.readouterr().out
        assert "malformed_column_count" in output
        assert "SECRET-EXTRA" not in output
        assert "PAT-DEF456" not in output
    finally:
        db.close()


def test_seed_cli_missing_file_is_nonzero_and_does_not_echo_path(tmp_path, monkeypatch, capsys):
    from scripts import seed_incidents

    missing_private_csv = tmp_path / "PAT-ABC123-missing.csv"
    monkeypatch.setattr(seed_incidents, "CSV_PATH", missing_private_csv)
    monkeypatch.setattr(sys, "argv", ["seed_incidents.py"])
    assert seed_incidents.main() == 1
    captured = capsys.readouterr()
    assert str(missing_private_csv) not in captured.err
    assert "PAT-ABC123" not in captured.err
    assert captured.err.startswith("Could not seed historical incidents.")


def test_seed_cli_metric_mismatch_returns_nonzero_and_closes_owned_database(tmp_path, monkeypatch, capsys):
    from scripts import seed_incidents

    class MismatchedDatabase:
        closed = False

        def summary(self):
            return {"by_status": {}, "by_category": {}, "by_branch": {}}

        def close(self):
            self.closed = True

    database = MismatchedDatabase()
    monkeypatch.setattr(seed_incidents, "IncidentDatabase", lambda: database)
    # An empty schema-valid synthetic CSV keeps this test independent of absent historical source data.
    csv_path = tmp_path / "synthetic-metric-mismatch.csv"
    monkeypatch.setattr(seed_incidents, "CSV_PATH", csv_path)
    csv_path.write_text(
        "incident_id,date,clinic_id,country,category,description,status,patient_id\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(sys, "argv", ["seed_incidents.py"])
    assert seed_incidents.main() == 1
    assert "DO NOT MATCH" in capsys.readouterr().out
    assert database.closed is True


def test_date_filters_and_empty_database(incident_client):
    client, headers, _ = incident_client
    assert client.get("/api/incidents", headers=headers).json() == []
    assert client.get("/api/incidents/summary", headers=headers).json() == {
        "total_incidents": 0, "by_status": {}, "by_category": {}, "by_origin": {}, "by_branch": {},
        "by_country": {"USA": {"total_incidents": 0, "open_incidents": 0}, "UK": {"total_incidents": 0, "open_incidents": 0}},
    }
    payload = {"title": "Facility notice", "description": "Synthetic facility notice", "category": "facility_issue", "origin": "branch", "branch": "tampa_bay"}
    client.post("/api/incidents", json=payload, headers=headers)
    assert len(client.get(f"/api/incidents?date_from={datetime.now(timezone.utc).date().isoformat()}", headers=headers).json()) == 1


def test_incident_retrieval_and_each_filter_are_applied(incident_client):
    client, headers, _ = incident_client
    base = {
        "description": "Synthetic incident used to verify list filters.",
        "origin": "internal",
        "branch": "central",
    }
    first = client.post(
        "/api/incidents",
        json={**base, "title": "Synthetic IT issue", "category": "it_system"},
        headers=headers,
    ).json()
    second = client.post(
        "/api/incidents",
        json={**base, "title": "Synthetic facility issue", "category": "facility_issue", "origin": "branch", "branch": "london_city"},
        headers=headers,
    ).json()

    assert client.get(f"/api/incidents/{first['id']}", headers=headers).json()["id"] == first["id"]
    assert {item["id"] for item in client.get("/api/incidents?status=open", headers=headers).json()} == {first["id"], second["id"]}
    assert [item["id"] for item in client.get("/api/incidents?origin=branch", headers=headers).json()] == [second["id"]]
    assert [item["id"] for item in client.get("/api/incidents?branch=london_city", headers=headers).json()] == [second["id"]]
    today = datetime.now(timezone.utc).date().isoformat()
    assert {item["id"] for item in client.get(f"/api/incidents?date_from={today}&date_to={today}", headers=headers).json()} == {first["id"], second["id"]}


def test_incident_missing_and_invalid_category_failures(incident_client):
    client, headers, _ = incident_client

    assert client.get("/api/incidents/missing", headers=headers).status_code == 404
    assert client.get("/api/incidents?branch=unknown-branch", headers=headers).status_code == 400
    assert client.get("/api/incidents?origin=unknown-origin", headers=headers).status_code == 400
