"""Business logic for account and profile operations."""

from datetime import datetime, timezone
from typing import Any

from passlib.hash import bcrypt

from ..database.auth import AuthDatabase
from ..models.auth import UserRole


class AuthService:
    """Encapsulate TinyDB operations and password handling."""

    def __init__(self, database: AuthDatabase) -> None:
        self.database = database

    def create_user(
        self,
        email: str,
        password: str,
        profile: dict[str, str],
    ) -> dict[str, Any]:
        normalized_email = email.strip().lower()
        if self.get_user_by_email(normalized_email) is not None:
            raise ValueError("A user with this email already exists")
        user_id = self.database.insert_user(
            {
                "email": normalized_email,
                "hashed_password": bcrypt.hash(password),
                "is_active": True,
                "role": UserRole.USER.value,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        self.database.insert_profile({"user_id": user_id, **profile})
        return self.get_user_by_id(user_id)  # type: ignore[return-value]

    def get_user_by_id(self, user_id: int) -> dict[str, Any] | None:
        return self.database.get_user_by_id(user_id)

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        return self.database.get_user_by_email(email.strip().lower())

    def get_all_users(self) -> list[dict[str, Any]]:
        return self.database.get_all_users()

    def update_user(self, user_id: int, fields: dict[str, Any]) -> dict[str, Any] | None:
        user = self.get_user_by_id(user_id)
        if user is None:
            return None
        changes = dict(fields)
        if "email" in changes:
            normalized_email = changes["email"].strip().lower()
            existing = self.get_user_by_email(normalized_email)
            if existing is not None and existing["id"] != user_id:
                raise ValueError("A user with this email already exists")
            changes["email"] = normalized_email
        if "password" in changes:
            changes["hashed_password"] = bcrypt.hash(changes.pop("password"))
        if "role" in changes and isinstance(changes["role"], UserRole):
            changes["role"] = changes["role"].value
        self.database.update_user(user_id, changes)
        return self.get_user_by_id(user_id)

    def delete_user(self, user_id: int) -> bool:
        return self.database.delete_user(user_id)

    def get_profile(self, user_id: int) -> dict[str, Any] | None:
        return self.database.get_profile_by_user_id(user_id)

    def update_profile(self, user_id: int, fields: dict[str, Any]) -> dict[str, Any] | None:
        if not self.database.update_profile(user_id, fields):
            return None
        return self.get_profile(user_id)

    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        try:
            return bcrypt.verify(password, hashed_password)
        except (TypeError, ValueError):
            return False
