"""Validated role and persistence-oriented account model."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr


class UserRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    USER = "user"


class User(BaseModel):
    id: int
    email: EmailStr
    hashed_password: str
    is_active: bool = True
    role: UserRole = UserRole.USER
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Profile(BaseModel):
    id: int
    user_id: int
    name: str = ""
    phone: str = ""
    address: str = ""
