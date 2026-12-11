"""Authentication and current-account routes."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import logging
from threading import Lock
from typing import Annotated
from urllib.parse import parse_qs, urlencode
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from jose import JWTError, jwt

from ..auth_dependencies import get_auth_database, get_current_user
from ..config import get_settings
from ..database.auth import AuthDatabase
from ..schemas.auth import (
    AuthMeResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    ResetPasswordRequest,
    TokenResponse,
)
from ..services.auth import AuthService
from ..services.email import EmailDeliveryError, send_password_reset_email

router = APIRouter(prefix="/auth")
logger = logging.getLogger(__name__)
FORGOT_PASSWORD_MESSAGE = "If that email address is registered, you will receive a password reset link shortly."
_rate_lock = Lock()
_forgot_attempts: dict[str, list[datetime]] = {}


def get_auth_service(database: Annotated[AuthDatabase, Depends(get_auth_database)]) -> AuthService:
    return AuthService(database)


def _rate_limit_key(request: Request, email: str) -> str:
    address = request.client.host if request.client else "unknown"
    return sha256(f"{address}:{email.strip().lower()}".encode()).hexdigest()


def _allow_forgot_attempt(keys: list[str]) -> bool:
    now = datetime.now(timezone.utc)
    with _rate_lock:
        windows = {
            key: [stamp for stamp in _forgot_attempts.get(key, []) if now - stamp < timedelta(hours=1)]
            for key in keys
        }
        if any(
            len(recent) >= (20 if key.startswith("ip:") else 5)
            for key, recent in windows.items()
        ):
            _forgot_attempts.update(windows)
            return False
        for key, recent in windows.items():
            recent.append(now)
            _forgot_attempts[key] = recent
        return True


@router.post("/login", response_model=TokenResponse)
async def login(request: Request, service: Annotated[AuthService, Depends(get_auth_service)]) -> TokenResponse:
    """Accept JSON credentials or the username/password OAuth2 form used by Swagger."""
    content_type = request.headers.get("content-type", "")
    if "application/x-www-form-urlencoded" in content_type:
        form = parse_qs((await request.body()).decode("utf-8"))
        email = (form.get("username") or form.get("email") or [""])[0]
        password = (form.get("password") or [""])[0]
    else:
        try:
            credentials = LoginRequest.model_validate(await request.json())
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail="Provide email and password") from exc
        email = str(credentials.email)
        password = credentials.password

    user = service.get_user_by_email(email)
    if user is None or not service.verify_password(password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Inactive account",
            headers={"WWW-Authenticate": "Bearer"},
        )

    settings = get_settings()
    if not settings.secret_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured",
        )
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    token = jwt.encode(
        {"sub": str(user["id"]), "exp": expires_at},
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return TokenResponse(access_token=token)


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> MessageResponse:
    email = str(payload.email).strip().lower()
    hashed_request_key = _rate_limit_key(request, email)
    address = request.client.host if request.client else "unknown"
    if not _allow_forgot_attempt([f"ip:{address}", f"email:{hashed_request_key}"]):
        return MessageResponse(message=FORGOT_PASSWORD_MESSAGE)

    user = service.get_user_by_email(email)
    settings = get_settings()
    reset_secret = settings.password_reset_secret_key
    if user is not None and user.get("is_active", False) and reset_secret:
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=settings.password_reset_expire_minutes)
        token_id = str(uuid4())
        token = jwt.encode(
            {
                "sub": str(user["id"]),
                "jti": token_id,
                "purpose": "password_reset",
                "iat": now,
                "exp": expires_at,
            },
            reset_secret,
            algorithm=settings.jwt_algorithm,
        )
        service.database.issue_password_reset_token(
            {
                "token_hash": sha256(token_id.encode()).hexdigest(),
                "user_id": user["id"],
                "expires_at": int(expires_at.timestamp()),
                "used": False,
            }
        )
        reset_url = f"{settings.frontend_base_url.rstrip('/')}/reset-password?{urlencode({'token': token})}"
        try:
            send_password_reset_email(email, reset_url, settings.password_reset_expire_minutes)
        except EmailDeliveryError as exc:
            logger.warning(
                "Password reset email delivery failed (exception_type=%s)",
                type(exc).__name__,
            )
            service.database.invalidate_password_reset_tokens(user["id"])
    return MessageResponse(message=FORGOT_PASSWORD_MESSAGE)


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> MessageResponse:
    settings = get_settings()
    reset_secret = settings.password_reset_secret_key
    invalid = HTTPException(status_code=400, detail="Reset token is invalid, expired, or already used.")
    if not reset_secret:
        raise invalid
    try:
        claims = jwt.decode(payload.token, reset_secret, algorithms=[settings.jwt_algorithm])
        user_id_claim = claims.get("sub")
        token_id = claims.get("jti")
        if (
            claims.get("purpose") != "password_reset"
            or not isinstance(user_id_claim, str)
            or not user_id_claim.isdigit()
            or not isinstance(token_id, str)
            or not token_id
            or "iat" not in claims
            or "exp" not in claims
        ):
            raise invalid
        user_id = int(user_id_claim)
    except (JWTError, ValueError, TypeError) as exc:
        raise invalid from exc

    user = service.get_user_by_id(user_id)
    if user is None:
        raise invalid
    token_hash = sha256(token_id.encode()).hexdigest()
    try:
        hashed_password = AuthService.hash_password(payload.new_password)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    consumed = service.database.consume_password_reset_token(
        token_hash, user_id, hashed_password, int(datetime.now(timezone.utc).timestamp())
    )
    if not consumed:
        raise invalid
    return MessageResponse(message="Your password has been reset successfully.")


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> MessageResponse:
    try:
        changed = service.change_password(
            current_user["id"], payload.current_password, payload.new_password
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not changed:
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    return MessageResponse(message="Your password has been changed successfully.")


@router.get("/me", response_model=AuthMeResponse)
def read_current_account(
    current_user: Annotated[dict, Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthMeResponse:
    profile = service.get_profile(current_user["id"])
    return AuthMeResponse(**{**current_user, "profile": profile})
