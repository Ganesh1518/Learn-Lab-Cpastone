"""Unit tests for AuthorizationService — RBAC + ownership checks (E1-S3)."""

import uuid

import pytest

from src.service.authorization_service import AuthenticatedActor, AuthorizationService
from src.types.enums import Role
from src.types.errors import AdminRoleRequiredException, ForbiddenResourceAccessException


def _actor(role: Role, user_id: uuid.UUID | None = None) -> AuthenticatedActor:
    return AuthenticatedActor(user_id=user_id or uuid.uuid4(), email="actor@example.com", role=role)


def test_require_admin_allows_admin() -> None:
    """AC-E1-S3-6: admin caller is allowed."""
    AuthorizationService.require_admin(_actor(Role.ADMIN))


@pytest.mark.parametrize("role", [Role.LEARNER, Role.INSTRUCTOR])
def test_require_admin_rejects_non_admin(role: Role) -> None:
    """AC-E1-S3-6: non-admin caller raises AdminRoleRequiredException (403)."""
    with pytest.raises(AdminRoleRequiredException) as exc_info:
        AuthorizationService.require_admin(_actor(role))
    assert exc_info.value.code == "ADMIN_ROLE_REQUIRED"


def test_require_self_or_admin_allows_self() -> None:
    """AC-E1-S3-1 (positive case): a learner accessing their own resource is allowed."""
    learner_id = uuid.uuid4()
    AuthorizationService.require_self_or_admin(_actor(Role.LEARNER, learner_id), learner_id)


def test_require_self_or_admin_allows_admin_for_any_resource() -> None:
    AuthorizationService.require_self_or_admin(_actor(Role.ADMIN), uuid.uuid4())


def test_require_self_or_admin_rejects_other_learner() -> None:
    """AC-E1-S3-1: learner attempting to access another learner's resource raises
    ForbiddenResourceAccessException (403)."""
    actor = _actor(Role.LEARNER, uuid.uuid4())
    other_learner_id = uuid.uuid4()

    with pytest.raises(ForbiddenResourceAccessException) as exc_info:
        AuthorizationService.require_self_or_admin(actor, other_learner_id)
    assert exc_info.value.code == "FORBIDDEN_RESOURCE_ACCESS"


def test_require_self_or_admin_rejects_instructor_accessing_others_resource() -> None:
    """AC-E1-S3-3: role alone (even a non-learner role) does not grant access to another
    user's resource — only self-ownership or admin does."""
    actor = _actor(Role.INSTRUCTOR, uuid.uuid4())

    with pytest.raises(ForbiddenResourceAccessException):
        AuthorizationService.require_self_or_admin(actor, uuid.uuid4())
