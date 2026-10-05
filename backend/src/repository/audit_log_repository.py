"""Data access for the audit_logs table. Append-only: exposes append() only, never
update()/delete() — this is a naming convention enforced by
tests/architecture/test_no_mutable_audit_access.py, not just a comment.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import AuditLog
from src.types.enums import AuditEntityType


class AuditLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def append(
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
        log = AuditLog(
            correlation_id=correlation_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            actor_id=actor_id,
            old_state=old_state,
            new_state=new_state,
            details=details or {},
        )
        self._session.add(log)
        await self._session.flush()
        return log
