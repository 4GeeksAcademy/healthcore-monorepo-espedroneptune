"""TinyDB persistence for authentication users and their profiles."""

from pathlib import Path
from contextlib import contextmanager
from threading import RLock
from typing import Any
from uuid import uuid4

from tinydb import Query, TinyDB

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows uses the in-process lock only.
    fcntl = None

DB_PATH = Path(__file__).parents[1] / "auth_db.json"


class AuthDatabase:
    """Store users and profiles in separate TinyDB tables."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db = TinyDB(str(db_path))
        self.users = self.db.table("users")
        self.profiles = self.db.table("profiles")
        self.password_reset_tokens = self.db.table("password_reset_tokens")

    def insert_user(self, user_data: dict[str, Any]) -> int:
        """Insert a TinyDB user with a stable UUID for audit foreign references."""
        data = dict(user_data)
        data.setdefault("uuid", str(uuid4()))
        return self.users.insert(data)

    def get_user_by_id(self, user_id: int) -> dict[str, Any] | None:
        document = self.users.get(doc_id=user_id)
        if document is None:
            return None
        if "uuid" not in document:
            self.users.update({"uuid": str(uuid4())}, doc_ids=[user_id])
            document = self.users.get(doc_id=user_id)
        return self._with_id(document)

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

    def update_user_and_invalidate_tokens(self, user_id: int, fields: dict[str, Any]) -> bool:
        token = Query()
        with self._reset_operation_lock():
            if self.users.get(doc_id=user_id) is None:
                return False
            self.users.update(fields, doc_ids=[user_id])
            if "hashed_password" in fields:
                self.password_reset_tokens.update({"used": True}, token.user_id == user_id)
            return True

    def delete_user(self, user_id: int) -> bool:
        if self.users.get(doc_id=user_id) is None:
            return False
        profile = Query()
        self.profiles.remove(profile.user_id == user_id)
        token = Query()
        self.password_reset_tokens.remove(token.user_id == user_id)
        self.users.remove(doc_ids=[user_id])
        return True

    def insert_password_reset_token(self, token_data: dict[str, Any]) -> None:
        self.password_reset_tokens.insert(token_data)

    def issue_password_reset_token(self, token_data: dict[str, Any]) -> None:
        """Replace existing reset tokens and persist the new token together."""
        token = Query()
        with self._reset_operation_lock():
            self.password_reset_tokens.update({"used": True}, token.user_id == token_data["user_id"])
            self.password_reset_tokens.insert(token_data)

    def consume_password_reset_token(
        self, token_hash: str, user_id: int, hashed_password: str, now_timestamp: int
    ) -> bool:
        """Atomically consume a valid token, update the password, and revoke peers."""
        token = Query()
        with self._reset_operation_lock():
            document = self.password_reset_tokens.get(
                (token.token_hash == token_hash) & (token.user_id == user_id)
            )
            if (
                document is None
                or document.get("used", True)
                or int(document.get("expires_at", 0)) <= now_timestamp
                or self.users.get(doc_id=user_id) is None
            ):
                return False
            self.users.update({"hashed_password": hashed_password}, doc_ids=[user_id])
            self.password_reset_tokens.update({"used": True}, token.user_id == user_id)
            return True

    def invalidate_password_reset_tokens(self, user_id: int) -> None:
        token = Query()
        with self._reset_operation_lock():
            self.password_reset_tokens.update({"used": True}, token.user_id == user_id)

    def update_password_and_invalidate_tokens(
        self, user_id: int, hashed_password: str, expected_hashed_password: str | None = None
    ) -> bool:
        """Update credentials and revoke reset links as one serialized operation."""
        token = Query()
        with self._reset_operation_lock():
            if self.users.get(doc_id=user_id) is None:
                return False
            current = self.users.get(doc_id=user_id)
            if expected_hashed_password is not None and current.get("hashed_password") != expected_hashed_password:
                return False
            self.users.update({"hashed_password": hashed_password}, doc_ids=[user_id])
            self.password_reset_tokens.update({"used": True}, token.user_id == user_id)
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

    @contextmanager
    def _reset_operation_lock(self):
        """Serialize token/password transitions across threads and Linux workers."""
        with _reset_token_lock:
            if fcntl is None:
                yield
                return
            with open(f"{self.db_path}.lock", "a") as lock_file:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
                try:
                    yield
                finally:
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


_database: AuthDatabase | None = None
_reset_token_lock = RLock()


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
