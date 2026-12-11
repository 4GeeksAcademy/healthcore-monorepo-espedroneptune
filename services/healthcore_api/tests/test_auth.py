"""Authentication, account, profile, and route protection tests."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jose import jwt

from services.healthcore_api.auth_dependencies import get_auth_database
from services.healthcore_api.config import get_settings
from services.healthcore_api.database.auth import AuthDatabase
from services.healthcore_api.main import app
from services.healthcore_api.middleware.error_handler import register_error_handlers
from services.healthcore_api.services.auth import AuthService
from services.healthcore_api.routers import auth as auth_router
from services.healthcore_api.services.email import EmailDeliveryError

SECRET = "test-only-secret-key-that-is-long-enough"


@pytest.fixture
def auth_context(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", SECRET)
    monkeypatch.setenv("PASSWORD_RESET_SECRET_KEY", "separate-reset-test-secret-long-enough")
    monkeypatch.setenv("FRONTEND_BASE_URL", "http://localhost:5173")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    get_settings.cache_clear()
    database = AuthDatabase(tmp_path / "auth-test.json")
    auth_router._forgot_attempts.clear()
    app.dependency_overrides[get_auth_database] = lambda: database
    try:
        with TestClient(app) as client:
            yield client, database
    finally:
        app.dependency_overrides.clear()
        database.close()
        get_settings.cache_clear()


def register(client: TestClient, email: str = "first@example.com", **values):
    payload = {"email": email, "password": "a-secure-password"}
    payload.update(values)
    return client.post("/users", json=payload)


def login(client: TestClient, email: str = "first@example.com") -> str:
    response = client.post("/auth/login", json={"email": email, "password": "a-secure-password"})
    assert response.status_code == 200
    return response.json()["access_token"]


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_registration_hashes_password_defaults_role_and_creates_profile(auth_context):
    client, database = auth_context
    response = register(client, name="Alex", phone="555-0101", address="Clinic Road")
    assert response.status_code == 201
    created = response.json()
    assert created["role"] == "user"
    assert "hashed_password" not in created
    stored = database.get_user_by_id(created["id"])
    assert stored["hashed_password"] != "a-secure-password"
    assert AuthService(database).verify_password("a-secure-password", stored["hashed_password"])
    assert database.get_profile_by_user_id(created["id"]) == {
        "user_id": created["id"],
        "name": "Alex",
        "phone": "555-0101",
        "address": "Clinic Road",
        "id": created["id"],
    }


def test_registration_rejects_role_and_duplicate_email(auth_context):
    client, _ = auth_context
    assert register(client).status_code == 201
    assert register(client, role="admin").status_code == 422
    assert register(client).status_code == 409


def test_registration_removes_user_when_profile_insertion_fails(auth_context, monkeypatch):
    _, database = auth_context

    def fail_profile_insert(_profile):
        raise RuntimeError("profile storage failure")

    monkeypatch.setattr(database, "insert_profile", fail_profile_insert)
    service = AuthService(database)

    with pytest.raises(RuntimeError, match="profile storage failure"):
        service.create_user("rollback@example.com", "a-secure-password", {"name": ""})
    assert database.get_user_by_email("rollback@example.com") is None


def test_invalid_email_and_password_payloads_rejected(auth_context):
    client, _ = auth_context
    assert client.post("/users", json={"email": "not-email", "password": "a-secure-password"}).status_code == 422
    assert client.post("/users", json={"email": "valid@example.com", "password": "short"}).status_code == 422


def test_login_token_and_authenticated_account(auth_context):
    client, _ = auth_context
    register(client)
    token = login(client)
    claims = jwt.decode(token, SECRET, algorithms=["HS256"])
    assert claims["sub"] == "1"
    assert "exp" in claims
    me = client.get("/auth/me", headers=auth_header(token))
    assert me.status_code == 200
    assert me.json()["email"] == "first@example.com"
    assert me.json()["role"] == "user"
    assert me.json()["profile"]["name"] == ""
    assert "hashed_password" not in me.text


def test_oauth2_form_login_works_for_swagger(auth_context):
    client, _ = auth_context
    register(client)
    response = client.post(
        "/auth/login",
        data={"username": "first@example.com", "password": "a-secure-password"},
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_login_malformed_json_returns_validation_error(auth_context):
    client, _ = auth_context
    response = client.post(
        "/auth/login",
        content='{"email":',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["message"] == "Provide email and password"


def test_bad_credentials_and_inactive_account_rejected(auth_context):
    client, database = auth_context
    register(client)
    bad = client.post("/auth/login", json={"email": "first@example.com", "password": "wrong-password"})
    assert bad.status_code == 401
    database.update_user(1, {"is_active": False})
    assert client.post("/auth/login", json={"email": "first@example.com", "password": "a-secure-password"}).status_code == 401


def test_missing_malformed_expired_and_inactive_tokens_return_401(auth_context):
    client, database = auth_context
    register(client)
    assert client.get("/users").status_code == 401
    assert client.get("/users", headers=auth_header("not.a.jwt")).status_code == 401
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        SECRET,
        algorithm="HS256",
    )
    assert client.get("/users", headers=auth_header(expired)).status_code == 401
    unknown = jwt.encode({"sub": "987", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, SECRET, algorithm="HS256")
    assert client.get("/users", headers=auth_header(unknown)).status_code == 401
    token = login(client)
    database.update_user(1, {"is_active": False})
    assert client.get("/auth/me", headers=auth_header(token)).status_code == 401


def test_user_list_and_owner_read_validate_success_edge_and_missing_records(auth_context):
    client, database = auth_context
    created = register(client)
    token = login(client)
    headers = auth_header(token)

    listed = client.get("/users", headers=headers)
    assert listed.status_code == 200
    assert [user["email"] for user in listed.json()] == ["first@example.com"]
    assert "hashed_password" not in listed.text

    owner = client.get(f"/users/{created.json()['id']}", headers=headers)
    assert owner.status_code == 200
    assert owner.json()["email"] == "first@example.com"
    assert client.get("/users/not-an-id", headers=headers).status_code == 422

    # Missing user lookups are distinguishable from cross-owner access denials.
    database.update_user(created.json()["id"], {"role": "admin"})
    headers = auth_header(login(client))
    assert client.get("/users/987654", headers=headers).status_code == 404

    malformed_update = client.put(
        f"/users/{created.json()['id']}",
        json={"password": "short"},
        headers=headers,
    )
    assert malformed_update.status_code == 422
    assert client.post("/auth/login", json={"email": "first@example.com", "password": "a-secure-password"}).status_code == 200
    assert client.put("/users/987654", json={"email": "missing@example.com"}, headers=headers).status_code == 404


def test_profile_read_update_and_cross_user_restrictions(auth_context):
    client, _ = auth_context
    first = register(client)
    second = register(client, email="second@example.com")
    token = login(client)
    assert client.get("/profiles/me", headers=auth_header(token)).json()["user_id"] == first.json()["id"]
    updated = client.put(
        "/profiles/me",
        json={"name": "Updated", "phone": "555-0102", "address": "New address"},
        headers=auth_header(token),
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Updated"
    assert client.get(f"/users/{second.json()['id']}", headers=auth_header(token)).status_code == 403
    assert client.put(f"/users/{first.json()['id']}", json={"role": "admin"}, headers=auth_header(token)).status_code == 403
    assert client.put(f"/users/{second.json()['id']}", json={"email": "changed@example.com"}, headers=auth_header(token)).status_code == 403
    assert client.delete(f"/users/{second.json()['id']}", headers=auth_header(token)).status_code == 403


def test_profile_update_rejects_oversized_field_without_changing_saved_profile(auth_context):
    client, database = auth_context
    created = register(client, name="Before update")
    token = login(client)
    original = database.get_profile_by_user_id(created.json()["id"])

    response = client.put(
        "/profiles/me",
        json={"name": "x" * 201, "phone": "555-0102", "address": "Still synthetic"},
        headers=auth_header(token),
    )

    assert response.status_code == 422
    assert database.get_profile_by_user_id(created.json()["id"]) == original


def test_owner_can_update_credentials_but_not_promote_and_deletion_removes_profile(auth_context):
    client, database = auth_context
    created = register(client, name="Owner")
    token = login(client)
    user_id = created.json()["id"]
    updated = client.put(
        f"/users/{user_id}",
        json={"email": "changed@example.com", "password": "changed-password"},
        headers=auth_header(token),
    )
    assert updated.status_code == 200
    assert "hashed_password" not in updated.text
    assert database.get_user_by_email("changed@example.com") is not None
    assert client.put(f"/users/{user_id}", json={"role": "manager"}, headers=auth_header(token)).status_code == 403
    assert client.delete(f"/users/{user_id}", headers=auth_header(token)).status_code == 204
    assert database.get_user_by_id(user_id) is None
    assert database.get_profile_by_user_id(user_id) is None


def test_admin_deleting_nonexistent_user_returns_not_found_without_side_effects(auth_context):
    client, database = auth_context
    register(client)
    database.update_user(1, {"role": "admin"})
    admin_token = login(client)

    response = client.delete("/users/987654", headers=auth_header(admin_token))

    assert response.status_code == 404
    assert database.get_user_by_id(1)["email"] == "first@example.com"
    assert database.get_profile_by_user_id(1) is not None


def test_forgot_password_is_generic_and_delivers_only_for_active_registered_account(auth_context, monkeypatch):
    client, _ = auth_context
    register(client)
    sent = []
    monkeypatch.setattr(auth_router, "send_password_reset_email", lambda *args: sent.append(args))

    registered = client.post("/auth/forgot-password", json={"email": "first@example.com"})
    unknown = client.post("/auth/forgot-password", json={"email": "unknown@example.com"})
    assert registered.status_code == unknown.status_code == 200
    assert registered.json() == unknown.json()
    assert len(sent) == 1
    assert sent[0][0] == "first@example.com"
    assert sent[0][1].startswith("http://localhost:5173/reset-password?token=")
    assert "access_token" not in registered.text


def test_forgot_password_rate_limit_stops_additional_email_and_token_side_effects(auth_context, monkeypatch):
    client, database = auth_context
    register(client)
    sent = []
    monkeypatch.setattr(auth_router, "send_password_reset_email", lambda *args: sent.append(args))

    responses = [
        client.post("/auth/forgot-password", json={"email": "first@example.com"})
        for _ in range(6)
    ]

    assert all(response.status_code == 200 for response in responses)
    assert all(response.json()["message"] == auth_router.FORGOT_PASSWORD_MESSAGE for response in responses)
    assert len(sent) == 5
    tokens = database.password_reset_tokens.all()
    assert len(tokens) == 5
    assert sum(token["used"] is False for token in tokens) == 1
    assert sum(token["used"] is True for token in tokens) == 4
    assert len({token["token_hash"] for token in tokens}) == 5


def test_password_email_failure_logs_no_recipient_or_reset_token(auth_context, monkeypatch, caplog):
    client, database = auth_context
    register(client)

    def fail_delivery(email, reset_url, _expires_minutes):
        raise EmailDeliveryError(f"failed for {email}: {reset_url}")

    monkeypatch.setattr(auth_router, "send_password_reset_email", fail_delivery)
    response = client.post("/auth/forgot-password", json={"email": "first@example.com"})

    assert response.status_code == 200
    assert response.json()["message"] == auth_router.FORGOT_PASSWORD_MESSAGE
    assert "first@example.com" not in caplog.text
    assert "reset-password?token=" not in caplog.text
    assert database.password_reset_tokens.all()[0]["used"] is True


def test_unexpected_exception_is_logged_without_sensitive_context(caplog):
    test_app = FastAPI()
    register_error_handlers(test_app)

    @test_app.get("/private/path")
    def fail():
        raise RuntimeError("patient@example.com bearer-secret /private/data")

    with TestClient(test_app, raise_server_exceptions=False) as client:
        response = client.get("/private/path")

    assert response.status_code == 500
    assert response.json()["error"]["message"] == "An unexpected error occurred."
    assert "Unhandled API exception" in caplog.text
    assert "patient@example.com" not in caplog.text
    assert "bearer-secret" not in caplog.text
    assert "/private/data" not in caplog.text


def test_reset_password_consumes_token_once_and_persists_used_state(auth_context, monkeypatch, tmp_path):
    client, database = auth_context
    created = register(client)
    sent = []
    monkeypatch.setattr(auth_router, "send_password_reset_email", lambda *args: sent.append(args))
    client.post("/auth/forgot-password", json={"email": "first@example.com"})
    token = parse_qs(urlparse(sent[0][1]).query)["token"][0]
    reset = client.post("/auth/reset-password", json={"token": token, "new_password": "new-secure-password"})
    assert reset.status_code == 200
    assert database.password_reset_tokens.all()[0]["used"] is True
    assert client.post("/auth/reset-password", json={"token": token, "new_password": "another-password"}).status_code == 400
    assert client.post("/auth/login", json={"email": "first@example.com", "password": "a-secure-password"}).status_code == 401
    assert client.post("/auth/login", json={"email": "first@example.com", "password": "new-secure-password"}).status_code == 200

    db_path = tmp_path / "auth-test.json"
    reopened = AuthDatabase(db_path)
    try:
        assert reopened.password_reset_tokens.all()[0]["used"] is True
        assert reopened.get_user_by_id(created.json()["id"]) is not None
    finally:
        reopened.close()


def test_new_recovery_request_invalidates_the_previous_token(auth_context, monkeypatch):
    client, database = auth_context
    register(client)
    sent = []
    monkeypatch.setattr(auth_router, "send_password_reset_email", lambda *args: sent.append(args))
    client.post("/auth/forgot-password", json={"email": "first@example.com"})
    first_token = parse_qs(urlparse(sent[-1][1]).query)["token"][0]
    client.post("/auth/forgot-password", json={"email": "first@example.com"})
    second_token = parse_qs(urlparse(sent[-1][1]).query)["token"][0]
    assert database.password_reset_tokens.all()[0]["used"] is True
    assert client.post("/auth/reset-password", json={"token": first_token, "new_password": "new-secure-password"}).status_code == 400
    assert client.post("/auth/reset-password", json={"token": second_token, "new_password": "new-secure-password"}).status_code == 200


def test_expired_or_unknown_reset_token_rejected(auth_context):
    client, database = auth_context
    register(client)
    unknown_token = jwt.encode(
        {"sub": "1", "jti": "untracked", "purpose": "password_reset", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        "separate-reset-test-secret-long-enough",
        algorithm="HS256",
    )
    assert client.post("/auth/reset-password", json={"token": unknown_token, "new_password": "new-secure-password"}).status_code == 400
    expired_jti = "expired-token-id"
    database.insert_password_reset_token({
        "token_hash": sha256(expired_jti.encode()).hexdigest(),
        "user_id": 1,
        "expires_at": int((datetime.now(timezone.utc) - timedelta(seconds=1)).timestamp()),
        "used": False,
    })
    expired_token = jwt.encode(
        {"sub": "1", "jti": expired_jti, "purpose": "password_reset", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        "separate-reset-test-secret-long-enough",
        algorithm="HS256",
    )
    assert client.post("/auth/reset-password", json={"token": expired_token, "new_password": "new-secure-password"}).status_code == 400


def test_reset_token_cannot_authenticate_and_access_token_cannot_reset(auth_context):
    client, _ = auth_context
    register(client)
    access_secret_signed_reset = jwt.encode(
        {"sub": "1", "purpose": "password_reset", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        SECRET,
        algorithm="HS256",
    )
    assert client.get("/auth/me", headers=auth_header(access_secret_signed_reset)).status_code == 401
    access_token = login(client)
    assert client.post("/auth/reset-password", json={"token": access_token, "new_password": "new-secure-password"}).status_code == 400


@pytest.mark.parametrize(
    ("payload", "expected_status"),
    [
        ({"email": "first@example.com", "password": ""}, 401),
        ({"email": "", "password": "a-secure-password"}, 422),
    ],
)
def test_login_rejects_empty_credentials(auth_context, payload, expected_status):
    client, _ = auth_context
    response = client.post("/auth/login", json=payload)
    assert response.status_code == expected_status


def test_forgot_password_rejects_invalid_email_without_creating_token(auth_context, monkeypatch):
    client, database = auth_context
    sent = []
    monkeypatch.setattr(auth_router, "send_password_reset_email", lambda *args: sent.append(args))

    response = client.post("/auth/forgot-password", json={"email": "not-an-email"})

    assert response.status_code == 422
    assert sent == []
    assert database.password_reset_tokens.all() == []


def test_access_token_with_invalid_signature_is_rejected(auth_context):
    client, _ = auth_context
    register(client)
    token = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        "different-test-signing-key-long-enough",
        algorithm="HS256",
    )

    response = client.get("/auth/me", headers=auth_header(token))

    assert response.status_code == 401


def test_profiles_report_missing_profile_without_cross_user_fallback(auth_context):
    client, database = auth_context
    created = register(client)
    token = login(client)
    database.profiles.truncate()

    response = client.get("/profiles/me", headers=auth_header(token))

    assert response.status_code == 404
    assert database.get_profile_by_user_id(created.json()["id"]) is None


def test_reset_password_rejects_password_over_bcrypt_byte_limit(auth_context, monkeypatch):
    client, database = auth_context
    register(client)
    sent = []
    monkeypatch.setattr(auth_router, "send_password_reset_email", lambda *args: sent.append(args))
    client.post("/auth/forgot-password", json={"email": "first@example.com"})
    token = parse_qs(urlparse(sent[0][1]).query)["token"][0]

    response = client.post(
        "/auth/reset-password",
        json={"token": token, "new_password": "é" * 37},
    )

    assert response.status_code == 422
    assert database.password_reset_tokens.all()[0]["used"] is False
    assert AuthService(database).verify_password(
        "a-secure-password", database.get_user_by_email("first@example.com")["hashed_password"]
    )


def test_auth_password_hashing_rejects_invalid_hashes_and_utf8_overflow():
    hashed = AuthService.hash_password("long-enough-test-password")

    assert hashed != "long-enough-test-password"
    assert AuthService.verify_password("long-enough-test-password", hashed)
    assert not AuthService.verify_password("another-password", hashed)
    assert not AuthService.verify_password("long-enough-test-password", "not-a-bcrypt-hash")
    with pytest.raises(ValueError, match="72 UTF-8 bytes"):
        AuthService.hash_password("é" * 37)


def test_reset_token_at_expiration_boundary_is_rejected(auth_context):
    _, database = auth_context
    created = AuthService(database).create_user("boundary@example.com", "a-secure-password", {})
    database.insert_password_reset_token({
        "token_hash": "boundary-hash",
        "user_id": created["id"],
        "expires_at": 1_800_000_000,
        "used": False,
    })

    consumed = database.consume_password_reset_token(
        "boundary-hash", created["id"], AuthService.hash_password("replacement-password"), 1_800_000_000
    )

    assert consumed is False
    assert database.password_reset_tokens.all()[0]["used"] is False
    assert AuthService(database).verify_password(
        "a-secure-password", database.get_user_by_id(created["id"])["hashed_password"]
    )


def test_change_password_requires_auth_and_current_password_and_revokes_reset_tokens(auth_context):
    client, database = auth_context
    register(client)
    assert client.post("/auth/change-password", json={"current_password": "a-secure-password", "new_password": "new-secure-password"}).status_code == 401
    token = login(client)
    headers = auth_header(token)
    assert client.post("/auth/change-password", json={"current_password": "wrong-password", "new_password": "new-secure-password"}, headers=headers).status_code == 400
    database.insert_password_reset_token({"token_hash": "test-hash", "user_id": 1, "expires_at": int((datetime.now(timezone.utc) + timedelta(minutes=5)).timestamp()), "used": False})
    changed = client.post("/auth/change-password", json={"current_password": "a-secure-password", "new_password": "new-secure-password"}, headers=headers)
    assert changed.status_code == 200
    assert database.password_reset_tokens.all()[0]["used"] is True
    assert client.post("/auth/login", json={"email": "first@example.com", "password": "a-secure-password"}).status_code == 401
    assert client.post("/auth/login", json={"email": "first@example.com", "password": "new-secure-password"}).status_code == 200


def test_admin_can_modify_role_and_duplicate_email_is_rejected(auth_context):
    client, database = auth_context
    register(client)
    register(client, email="second@example.com")
    database.update_user(1, {"role": "admin"})
    admin_token = login(client)
    promoted = client.put("/users/2", json={"role": "manager"}, headers=auth_header(admin_token))
    assert promoted.status_code == 200
    duplicate = client.put("/users/2", json={"email": "first@example.com"}, headers=auth_header(admin_token))
    assert duplicate.status_code == 409


def test_protected_supplier_routes_accept_valid_token_and_reject_missing_token(auth_context):
    client, _ = auth_context
    register(client)
    token = login(client)
    assert client.get("/api/v1/suppliers").status_code == 401
    headers = auth_header(token)
    payload = {
        "name": "Northstar Health",
        "country": "USA",
        "categories": ["clinical_software"],
        "monthly_rate": 1250,
        "currency": "USD",
    }
    created = client.post("/api/v1/suppliers", json=payload, headers=headers)
    assert created.status_code == 201
    supplier_id = created.json()["id"]
    assert client.get("/api/v1/suppliers", headers=headers).status_code == 200
    assert client.get(f"/api/v1/suppliers/{supplier_id}", headers=headers).status_code == 200
    assert client.patch(f"/api/v1/suppliers/{supplier_id}/rate", json={"monthly_rate": 1500}, headers=headers).status_code == 200
    assert client.patch(f"/api/v1/suppliers/{supplier_id}/status", json={"status": "suspended"}, headers=headers).status_code == 200
    assert client.delete(f"/api/v1/suppliers/{supplier_id}", headers=headers).status_code == 204
