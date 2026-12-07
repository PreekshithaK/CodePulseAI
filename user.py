"""User models: registration/login payloads, the stored document, and the public response."""

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, EmailStr, Field

Role = Literal["interviewer", "student"]


class UserCreate(BaseModel):
    """Body of POST /api/auth/register."""

    full_name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: Role


class UserLogin(BaseModel):
    """Body of POST /api/auth/login."""

    email: EmailStr
    password: str


class UserDoc(BaseModel):
    """users collection document — password_hash never leaves the backend."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    full_name: str
    email: str
    password_hash: str
    role: Role
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserPublic(BaseModel):
    """Safe response shape (mirrors the TS `User` interface)."""

    id: str
    full_name: str
    email: str
    role: Role
    created_at: datetime
    updated_at: datetime
