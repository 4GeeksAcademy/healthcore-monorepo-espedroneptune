"""TinyDB persistence for authentication users and their profiles."""

from pathlib import Path
from typing import Any

from tinydb import Query, TinyDB

DB_PATH = Path(__file__).parents[1] / "auth_db.json"


class AuthDatabase:
    """Store users and profiles in separate TinyDB tables."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db = TinyDB(str(db_path))
        self.users = self.db.table("users")
        self.profiles = self.db.table("profiles")

    def insert_user(self, user_data: dict[str, Any]) -> int:
        return self.users.insert(user_data)

    def get_user_by_id(self, user_id: int) -> dict[str, Any] | None:
        document = self.users.get(doc_id=user_id)
        return self._with_id(document) if document is not None else None

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        user = Query()
        document = self.users.get(user.email == email)
        return self._with_id(document) if document is not None else None

    def get_all_users(self) -> list[dict[str, Any]]:
        return [self._with_id(document) for document in self.users.all()]

    def update_user(self, user_id: int, fields: dict[str, Any]) -> bool:
        if self.users.get(doc_id=user_id) is None:
            return False
        self.users.update(fields, doc_ids=[user_id])
        return True

    def delete_user(self, user_id: int) -> bool:
        if self.users.get(doc_id=user_id) is None:
            return False
        profile = Query()
        self.profiles.remove(profile.user_id == user_id)
        self.users.remove(doc_ids=[user_id])
        return True

    def insert_profile(self, profile_data: dict[str, Any]) -> int:
        return self.profiles.insert(profile_data)

    def get_profile_by_user_id(self, user_id: int) -> dict[str, Any] | None:
        profile = Query()
        document = self.profiles.get(profile.user_id == user_id)
        return self._with_id(document) if document is not None else None

    def update_profile(self, user_id: int, fields: dict[str, Any]) -> bool:
        profile = Query()
        if self.profiles.get(profile.user_id == user_id) is None:
            return False
        self.profiles.update(fields, profile.user_id == user_id)
        return True

    @staticmethod
    def _with_id(document: Any) -> dict[str, Any]:
        result = dict(document)
        result["id"] = document.doc_id
        return result

    def close(self) -> None:
        self.db.close()


_database: AuthDatabase | None = None


def get_database() -> AuthDatabase:
    """Return the lazily created authentication TinyDB connection."""
    global _database
    if _database is None:
        _database = AuthDatabase()
    return _database


def close_database() -> None:
    """Close the shared auth database during application shutdown."""
    global _database
    if _database is not None:
        _database.close()
        _database = None
