"""Pydantic request/response DTOs for the auth and admin user-management endpoints.

Fields are Optional so that a missing field produces the AC-mandated 400 MISSING_FIELD error
(raised explicitly in src/service/auth_service.py) instead of FastAPI's default 422 response.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from src.types.enums import Role


class RegisterRequest(BaseModel):
    email: str | None = None
    password: str | None = None
    name: str | None = None


class RegisterResponse(BaseModel):
    user_id: UUID
    email: str
    name: str
    role: Role
    created_at: datetime


class LoginRequest(BaseModel):
    email: str | None = None
    password: str | None = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class CreateUserAsAdminRequest(BaseModel):
    email: str | None = None
    password: str | None = None
    name: str | None = None
    role: Role = Role.LEARNER


class RoleUpdateRequest(BaseModel):
    role: Role


class RoleUpdateResponse(BaseModel):
    user_id: UUID
    role: Role
