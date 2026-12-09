"""Authentication and current-account routes."""

from datetime import datetime, timedelta, timezone
from typing import Annotated
from urllib.parse import parse_qs

from fastapi import APIRouter, Depends, HTTPException, Request, status
from jose import jwt

from ..auth_dependencies import get_auth_database, get_current_user
from ..config import get_settings
from ..database.auth import AuthDatabase
from ..schemas.auth import AuthMeResponse, LoginRequest, TokenResponse, UserResponse
from ..services.auth import AuthService

router = APIRouter(prefix="/auth")


def get_auth_service(database: Annotated[AuthDatabase, Depends(get_auth_database)]) -> AuthService:
    return AuthService(database)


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
        except Exception as exc:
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


@router.get("/me", response_model=AuthMeResponse)
def read_current_account(
    current_user: Annotated[dict, Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthMeResponse:
    profile = service.get_profile(current_user["id"])
    return AuthMeResponse(**{**current_user, "profile": profile})
