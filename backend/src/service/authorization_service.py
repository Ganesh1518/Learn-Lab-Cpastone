"""RBAC + ownership checks, re-validated independently of the API layer (E1-S3).

Defense in depth: src/api/deps.py extracts the actor's role from the verified JWT only (never
from a client-supplied field); this service re-checks role/ownership against that actor
regardless of which route called it, so a future route that forgets its own check still fails
closed.
"""

import uuid
from dataclasses import dataclass

from src.types.enums import Role
from src.types.errors import AdminRoleRequiredException, ForbiddenResourceAccessException


@dataclass(frozen=True)
class AuthenticatedActor:
    """The identity derived from a verified JWT — never from client-supplied input."""

    user_id: uuid.UUID
    email: str
    role: Role


class AuthorizationService:
    @staticmethod
    def require_admin(actor: AuthenticatedActor) -> None:
        """E1-S3 AC6: admin role required for POST /admin/users, PATCH /admin/users/{id}/role."""
        if actor.role != Role.ADMIN:
            raise AdminRoleRequiredException()

    @staticmethod
    def require_self_or_admin(actor: AuthenticatedActor, resource_owner_id: uuid.UUID) -> None:
        """E1-S3 AC1: a learner may only access their own resources; admin may access any."""
        if actor.role != Role.ADMIN and actor.user_id != resource_owner_id:
            raise ForbiddenResourceAccessException()
