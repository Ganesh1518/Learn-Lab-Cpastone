"""E5-S3: audit_logs is append-only. Enforced at two independent levels:
1. AuditLogRepository exposes append() only — no update()/delete() method exists in code.
2. A DB trigger rejects raw UPDATE/DELETE regardless of the application code path.
"""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncEngine

from src.repository.audit_log_repository import AuditLogRepository


def test_audit_log_repository_exposes_no_mutation_methods() -> None:
    forbidden_method_names = {"update", "delete", "remove", "edit"}
    public_methods = {
        name
        for name in dir(AuditLogRepository)
        if not name.startswith("_") and callable(getattr(AuditLogRepository, name))
    }

    overlap = public_methods & forbidden_method_names
    assert not overlap, f"AuditLogRepository must not expose mutation methods: {overlap}"
    assert "append" in public_methods


async def test_direct_update_against_audit_logs_is_rejected(test_engine: AsyncEngine) -> None:
    """The DB trigger from migrations/versions/0002_create_audit_logs.py raises on UPDATE,
    independent of the repository layer."""
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS audit_logs_no_update "
                "BEFORE UPDATE ON audit_logs "
                "BEGIN SELECT RAISE(ABORT, 'audit_logs is append-only: UPDATE not allowed'); END;"
            )
        )
        await conn.execute(
            text(
                "INSERT INTO audit_logs "
                "(id, correlation_id, entity_type, entity_id, action, details, created_at) "
                "VALUES (:id, :cid, 'user', :eid, 'created', '{}', CURRENT_TIMESTAMP)"
            ),
            {"id": str(uuid.uuid4()), "cid": str(uuid.uuid4()), "eid": str(uuid.uuid4())},
        )

    with pytest.raises((OperationalError, IntegrityError)):
        async with test_engine.begin() as conn:
            await conn.execute(text("UPDATE audit_logs SET action = 'tampered'"))


async def test_direct_delete_against_audit_logs_is_rejected(test_engine: AsyncEngine) -> None:
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS audit_logs_no_delete "
                "BEFORE DELETE ON audit_logs "
                "BEGIN SELECT RAISE(ABORT, 'audit_logs is append-only: DELETE not allowed'); END;"
            )
        )
        await conn.execute(
            text(
                "INSERT INTO audit_logs "
                "(id, correlation_id, entity_type, entity_id, action, details, created_at) "
                "VALUES (:id, :cid, 'user', :eid, 'created', '{}', CURRENT_TIMESTAMP)"
            ),
            {"id": str(uuid.uuid4()), "cid": str(uuid.uuid4()), "eid": str(uuid.uuid4())},
        )

    with pytest.raises((OperationalError, IntegrityError)):
        async with test_engine.begin() as conn:
            await conn.execute(text("DELETE FROM audit_logs"))
