"""PII-scrubbing audit log writer (E5-S3). Depends on repository/, types/, config/.

NFR-03 / E5-S3 AC6: audit logs never contain plaintext email, name, password, or JWT token
values. `actor_id` and `entity_id` are always opaque UUIDs; `details` is scrubbed before insert.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.audit_log_repository import AuditLogRepository
from src.repository.models import AuditLog
from src.types.enums import AuditEntityType, Role
from src.types.errors import PiiInAuditDetailsException

_FORBIDDEN_DETAIL_KEYS = frozenset({"email", "password", "name", "token"})


class AuditService:
    def __init__(self, repository: AuditLogRepository) -> None:
        self._repository = repository

    async def log_user_created(self, *, user_id: uuid.UUID, correlation_id: uuid.UUID) -> AuditLog:
        """E5-S3 AC1: POST /api/auth/register creates an audit_log entry with
        entity_type=user, action=created, actor_id=None (system action)."""
        return await self._record(
            correlation_id=correlation_id,
            entity_type=AuditEntityType.USER,
            entity_id=user_id,
            action="created",
            actor_id=None,
        )

    async def log_role_changed(
        self,
        *,
        actor_id: uuid.UUID,
        target_user_id: uuid.UUID,
        old_role: Role,
        new_role: Role,
        correlation_id: uuid.UUID,
    ) -> AuditLog:
        """Audit-completeness requirement: PATCH /admin/users/{id}/role must be logged with
        actor_id, target user id, and old/new role — no email/name (NFR-03)."""
        return await self._record(
            correlation_id=correlation_id,
            entity_type=AuditEntityType.USER,
            entity_id=target_user_id,
            action="role_changed",
            actor_id=actor_id,
            old_state=old_role.value,
            new_state=new_role.value,
        )

    async def log_course_state_changed(
        self,
        *,
        course_id: uuid.UUID,
        actor_id: uuid.UUID,
        old_state: str,
        new_state: str,
        action: str,
        correlation_id: uuid.UUID,
    ) -> AuditLog:
        """E2-S3 AC6: course state transitions (published/unpublished/archived) are
        audit-logged with old/new state."""
        return await self._record(
            correlation_id=correlation_id,
            entity_type=AuditEntityType.COURSE,
            entity_id=course_id,
            action=action,
            actor_id=actor_id,
            old_state=old_state,
            new_state=new_state,
        )

    async def log_enrollment_created(
        self,
        *,
        enrollment_id: uuid.UUID,
        learner_id: uuid.UUID,
        course_id: uuid.UUID,
        correlation_id: uuid.UUID,
    ) -> AuditLog:
        """E5-S3 AC3: POST /api/enrollments creates an audit_log entry with
        entity_type=enrollment, action=created, learner_id masked as the opaque actor_id."""
        return await self._record(
            correlation_id=correlation_id,
            entity_type=AuditEntityType.ENROLLMENT,
            entity_id=enrollment_id,
            action="created",
            actor_id=learner_id,
            details={"course_id": str(course_id)},
        )

    async def log_lesson_completed(
        self,
        *,
        completion_id: uuid.UUID,
        learner_id: uuid.UUID,
        lesson_id: uuid.UUID,
        correlation_id: uuid.UUID,
    ) -> AuditLog:
        """E5-S3 AC5: POST .../lessons/{id}/complete creates an audit_log entry with
        entity_type=lesson_completion, action=completed, learner_id masked as actor_id."""
        return await self._record(
            correlation_id=correlation_id,
            entity_type=AuditEntityType.LESSON_COMPLETION,
            entity_id=completion_id,
            action="completed",
            actor_id=learner_id,
            details={"lesson_id": str(lesson_id)},
        )

    async def log_quiz_attempt_submitted(
        self,
        *,
        attempt_id: uuid.UUID,
        learner_id: uuid.UUID,
        quiz_id: uuid.UUID,
        score: int,
        correlation_id: uuid.UUID,
    ) -> AuditLog:
        """E4-S2/E5-S3: POST .../attempts creates an audit_log entry with
        entity_type=quiz_attempt, action=submitted, learner_id masked as actor_id. `score` is
        not PII (data-models.md §11 example) so it is safe in `details`."""
        return await self._record(
            correlation_id=correlation_id,
            entity_type=AuditEntityType.QUIZ_ATTEMPT,
            entity_id=attempt_id,
            action="submitted",
            actor_id=learner_id,
            details={"quiz_id": str(quiz_id), "score": score},
        )

    async def _record(
        self,
        *,
        correlation_id: uuid.UUID,
        entity_type: AuditEntityType,
        entity_id: uuid.UUID,
        action: str,
        actor_id: uuid.UUID | None = None,
        old_state: str | None = None,
        new_state: str | None = None,
        details: dict[str, object] | None = None,
    ) -> AuditLog:
        scrubbed_details = self._scrub(details or {})
        return await self._repository.append(
            correlation_id=correlation_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            actor_id=actor_id,
            old_state=old_state,
            new_state=new_state,
            details=scrubbed_details,
        )

    @staticmethod
    def _scrub(details: dict[str, object]) -> dict[str, object]:
        for key in details:
            if key.lower() in _FORBIDDEN_DETAIL_KEYS:
                raise PiiInAuditDetailsException(key)
        return details


def build_audit_service(session: AsyncSession) -> AuditService:
    """Factory used by the API layer so routers depend on service/, never repository/
    directly (specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere")."""
    return AuditService(AuditLogRepository(session))
