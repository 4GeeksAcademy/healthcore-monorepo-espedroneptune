"""Account registration and protected account management routes."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Response, status

from ..auth_dependencies import get_auth_database, get_current_user
from ..database.auth import AuthDatabase
from ..schemas.auth import UserCreate, UserResponse, UserUpdate
from ..services.auth import AuthService

router = APIRouter(prefix="/users")


def get_auth_service(database: Annotated[AuthDatabase, Depends(get_auth_database)]) -> AuthService:
    return AuthService(database)


def require_owner_or_admin(target_id: int, current_user: dict[str, Any]) -> None:
    if current_user["id"] != target_id and current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not permitted to access this account")


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: UserCreate,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> UserResponse:
    try:
        profile = payload.profile.model_dump() if payload.profile is not None else {
            "name": payload.name,
            "phone": payload.phone,
            "address": payload.address,
        }
        user = service.create_user(
            str(payload.email), payload.password, profile
        )
    except ValueError as exc:
        if str(exc).startswith("Password "):
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return UserResponse(**user)


@router.get("", response_model=list[UserResponse])
def list_users(
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> list[UserResponse]:
    return [UserResponse(**user) for user in service.get_all_users()]


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    current_user: Annotated[dict[str, Any], Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> UserResponse:
    require_owner_or_admin(user_id, current_user)
    user = service.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse(**user)


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    payload: UserUpdate,
    current_user: Annotated[dict[str, Any], Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> UserResponse:
    require_owner_or_admin(user_id, current_user)
    updates = payload.model_dump(exclude_unset=True, exclude_none=True)
    if "role" in updates and current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only admins may modify roles")
    try:
        user = service.update_user(user_id, updates)
    except ValueError as exc:
        if str(exc).startswith("Password "):
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse(**user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    current_user: Annotated[dict[str, Any], Depends(get_current_user)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> Response:
    require_owner_or_admin(user_id, current_user)
    if not service.delete_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
