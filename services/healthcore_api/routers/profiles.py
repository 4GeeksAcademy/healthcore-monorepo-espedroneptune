"""Protected self-service profile routes."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from ..auth_dependencies import get_auth_database, get_current_user
from ..database.auth import AuthDatabase
from ..schemas.auth import ProfileResponse, ProfileUpdate
from ..services.auth import AuthService

router = APIRouter(prefix="/profiles")


def get_auth_service(database: Annotated[AuthDatabase, Depends(get_auth_database)]) -> AuthService:
    return AuthService(database)


@router.get("/me", response_model=ProfileResponse)
def read_my_profile(
    current_user: Annotated[dict[str, Any], Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> ProfileResponse:
    profile = service.get_profile(current_user["id"])
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return ProfileResponse(**profile)


@router.put("/me", response_model=ProfileResponse)
def update_my_profile(
    payload: ProfileUpdate,
    current_user: Annotated[dict[str, Any], Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> ProfileResponse:
    profile = service.update_profile(current_user["id"], payload.model_dump())
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return ProfileResponse(**profile)
