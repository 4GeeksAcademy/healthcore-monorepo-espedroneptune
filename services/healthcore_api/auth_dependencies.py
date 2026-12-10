"""Authentication dependencies shared by protected API routes."""

from typing import Annotated, Any

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from .config import get_settings
from .database.auth import AuthDatabase, get_database

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_auth_database() -> AuthDatabase:
    """Provide the shared TinyDB adapter for auth service dependencies."""
    return get_database()


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    database: Annotated[AuthDatabase, Depends(get_auth_database)],
) -> dict[str, Any]:
    """Validate bearer token and return its active TinyDB user."""
    settings = get_settings()
    if not settings.secret_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured",
        )
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        subject = payload.get("sub")
        if (
            not isinstance(subject, str)
            or not subject.isdigit()
            or "exp" not in payload
            or payload.get("purpose") == "password_reset"
        ):
            raise unauthorized
        user_id = int(subject)
    except (JWTError, ValueError, TypeError) as exc:
        raise unauthorized from exc

    user = database.get_user_by_id(user_id)
    if user is None or not user.get("is_active", False):
        raise unauthorized
    return user


CurrentUser = Annotated[dict[str, Any], Depends(get_current_user)]
