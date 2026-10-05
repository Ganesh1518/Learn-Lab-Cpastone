"""NFR-03 / E5-S3 AC6: learner PII must never appear in plaintext in audit logs or request logs."""

import logging

from httpx import AsyncClient
from sqlalchemy import select

from src.api.middleware.logging import JsonFormatter
from src.repository.models import AuditLog


async def test_registration_creates_audit_log_without_plaintext_pii(
    client: AsyncClient, app
) -> None:
    """AC-E5-S3-1, AC-E5-S3-6: POST /auth/register creates an audit_log row (entity_type=user,
    action=created) whose columns never contain the registrant's plaintext email, name, or
    password."""
    email = "sensitive.learner@example.com"
    password = "correct-horse-battery"
    name = "Sensitive Learner"

    response = await client.post(
        "/api/auth/register", json={"email": email, "password": password, "name": name}
    )
    assert response.status_code == 201

    async with app.state.session_factory() as session:
        result = await session.execute(select(AuditLog))
        logs = result.scalars().all()

    assert len(logs) == 1
    log = logs[0]
    assert log.entity_type.value == "user"
    assert log.action == "created"
    assert log.actor_id is None

    serialized = f"{log.entity_type} {log.action} {log.old_state} {log.new_state} {log.details}"
    assert email not in serialized
    assert password not in serialized
    assert name not in serialized


async def test_request_log_body_never_contains_plaintext_password(
    client: AsyncClient, caplog
) -> None:
    """NFR-03: structured request logs (method/path/status/duration) never echo request body
    contents, so a plaintext password can never leak into them."""
    password = "correct-horse-battery-unique-marker"

    with caplog.at_level(logging.INFO, logger="learnlab.request"):
        await client.post(
            "/api/auth/register",
            json={"email": "logged.user@example.com", "password": password, "name": "Logged"},
        )

    for record in caplog.records:
        assert password not in JsonFormatter().format(record)
