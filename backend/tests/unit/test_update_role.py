"""Unit tests for AuthService.update_role, including the race/invariant-violation path where
the repository's second lookup unexpectedly returns None after the first lookup found the user.
"""

import uuid

import pytest

from src.service.auth_service import AuthService
from src.types.enums import Role
from src.types.errors import UserNotFoundException
from tests.unit.test_auth_service import FakeUserRepository


async def test_update_role_returns_none_for_nonexistent_user() -> None:
    auth_service = AuthService(FakeUserRepository())  # type: ignore[arg-type]

    result = await auth_service.update_role(uuid.uuid4(), Role.INSTRUCTOR)

    assert result is None


async def test_update_role_changes_role_and_reports_old_role() -> None:
    repository = FakeUserRepository()
    auth_service = AuthService(repository)  # type: ignore[arg-type]
    user = await auth_service.register(
        email="role.change@example.com", password="correct-horse-battery", name="Role Change"
    )

    result = await auth_service.update_role(user.id, Role.INSTRUCTOR)

    assert result is not None
    assert result.old_role == Role.LEARNER
    assert result.user.role == Role.INSTRUCTOR


class _VanishingUpdateRepository(FakeUserRepository):
    """Simulates the user existing at get_by_id time but the subsequent update_role() call
    returning None — an invariant violation this codebase has no real code path to trigger
    today (no user-delete feature), but which must still fail loudly rather than silently
    wrapping None in a RoleUpdateResult."""

    async def update_role(self, user_id: uuid.UUID, role: Role) -> None:  # type: ignore[override]
        return None


async def test_update_role_raises_explicit_error_when_repository_unexpectedly_returns_none() -> (
    None
):
    repository = _VanishingUpdateRepository()
    auth_service = AuthService(repository)  # type: ignore[arg-type]
    user = await auth_service.register(
        email="vanishing.user@example.com", password="correct-horse-battery", name="Vanishing"
    )

    with pytest.raises(UserNotFoundException) as exc_info:
        await auth_service.update_role(user.id, Role.INSTRUCTOR)

    assert exc_info.value.code == "USER_NOT_FOUND"
