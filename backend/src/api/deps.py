"""Shared FastAPI dependencies: DB session, settings, and JWT authentication.

get_current_user is the API-layer authentication boundary (NFR-04): it verifies the JWT and
builds the actor from verified claims only — a client-supplied `role` field in the body or
headers is never consulted (E1-S3 AC3).
"""

import uuid
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import Settings, get_settings
from src.service.auth_service import AuthService
from src.service.authorization_service import AuthenticatedActor, AuthorizationService
from src.types.errors import UnauthenticatedException


async def get_db(request: Request) -> AsyncGenerator[AsyncSession, None]:
    async with request.app.state.session_factory() as session:
        yield session
        await session.commit()


DbSession = Annotated[AsyncSession, Depends(get_db)]


def get_correlation_id(request: Request) -> uuid.UUID:
    """CorrelationIdMiddleware always sets a valid UUID string before the route runs; the
    fallback here is defense in depth, not the primary fix for malformed client input."""
    raw_value = getattr(request.state, "correlation_id", None)
    try:
        return uuid.UUID(raw_value) if raw_value else uuid.uuid4()
    except ValueError:
        return uuid.uuid4()


CorrelationId = Annotated[uuid.UUID, Depends(get_correlation_id)]


def get_settings_dep() -> Settings:
    return get_settings()


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]


async def get_current_user(
    settings: SettingsDep,
    authorization: Annotated[str | None, Header()] = None,
) -> AuthenticatedActor:
    if not authorization or not authorization.startswith("Bearer "):
        raise UnauthenticatedException()
    token = authorization.removeprefix("Bearer ")
    return AuthService.verify_token(token, settings.jwt_secret)


CurrentUser = Annotated[AuthenticatedActor, Depends(get_current_user)]


async def require_admin(actor: CurrentUser) -> AuthenticatedActor:
    AuthorizationService.require_admin(actor)
    return actor


AdminUser = Annotated[AuthenticatedActor, Depends(require_admin)]


async def get_optional_current_user(
    settings: SettingsDep,
    authorization: Annotated[str | None, Header()] = None,
) -> AuthenticatedActor | None:
    """For endpoints that are public for PUBLISHED resources but owner/admin-gated otherwise
    (e.g. GET /api/courses/{id}) — a missing/invalid token means "anonymous caller", not a 401,
    since the service layer decides visibility based on resource state."""
    if not authorization:
        return None
    try:
        return await get_current_user(settings, authorization)
    except UnauthenticatedException:
        return None


OptionalUser = Annotated[AuthenticatedActor | None, Depends(get_optional_current_user)]
