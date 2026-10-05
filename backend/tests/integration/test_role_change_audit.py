"""Integration tests: PATCH /admin/users/{id}/role must write an immutable, PII-free audit
entry (audit-completeness requirement: role changes must be audited).
"""

from httpx import AsyncClient
from sqlalchemy import select

from src.repository.models import AuditLog
from src.repository.user_repository import UserRepository
from src.service.auth_service import AuthService
from src.types.enums import Role


async def _seed_admin(app, *, email: str, name: str) -> None:
    async with app.state.session_factory() as session:
        auth_service = AuthService(UserRepository(session))
        await auth_service.register(
            email=email, password="correct-horse-battery", name=name, role=Role.ADMIN
        )
        await session.commit()


async def _register_and_login(client: AsyncClient, *, email: str, name: str) -> str:
    await client.post(
        "/api/auth/register",
        json={"email": email, "password": "correct-horse-battery", "name": name},
    )
    response = await client.post(
        "/api/auth/login", json={"email": email, "password": "correct-horse-battery"}
    )
    return response.json()["access_token"]


async def test_role_change_writes_audit_entry_with_old_and_new_role(
    client: AsyncClient, app
) -> None:
    await _seed_admin(app, email="admin.role.audit@example.com", name="Admin Role Audit")
    admin_login = await client.post(
        "/api/auth/login",
        json={"email": "admin.role.audit@example.com", "password": "correct-horse-battery"},
    )
    admin_token = admin_login.json()["access_token"]

    import jwt as pyjwt

    admin_id = pyjwt.decode(admin_token, options={"verify_signature": False})["user_id"]

    target_token = await _register_and_login(
        client, email="promote.target@example.com", name="Promote Target"
    )
    target_id = pyjwt.decode(target_token, options={"verify_signature": False})["user_id"]

    response = await client.patch(
        f"/api/admin/users/{target_id}/role",
        json={"role": "instructor"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200

    async with app.state.session_factory() as session:
        result = await session.execute(select(AuditLog).where(AuditLog.action == "role_changed"))
        logs = result.scalars().all()

    assert len(logs) == 1
    log = logs[0]
    assert str(log.entity_id) == target_id
    assert str(log.actor_id) == admin_id
    assert log.old_state == "learner"
    assert log.new_state == "instructor"
    assert log.entity_type.value == "user"

    # No plaintext PII anywhere on the row.
    serialized = f"{log.old_state} {log.new_state} {log.action} {log.details}"
    assert "promote.target@example.com" not in serialized
    assert "Promote Target" not in serialized


async def test_role_change_audit_entry_is_append_only(client: AsyncClient, app) -> None:
    """The role-change entry is written through the same append()-only repository as every
    other audit entry — covered structurally by
    tests/architecture/test_no_mutable_audit_access.py; this test just confirms exactly one row
    is written per role change (no duplicate writes)."""
    await _seed_admin(app, email="admin.role.audit.two@example.com", name="Admin Two")
    admin_login = await client.post(
        "/api/auth/login",
        json={"email": "admin.role.audit.two@example.com", "password": "correct-horse-battery"},
    )
    admin_token = admin_login.json()["access_token"]

    import jwt as pyjwt

    target_token = await _register_and_login(
        client, email="promote.target.two@example.com", name="Promote Target Two"
    )
    target_id = pyjwt.decode(target_token, options={"verify_signature": False})["user_id"]

    await client.patch(
        f"/api/admin/users/{target_id}/role",
        json={"role": "instructor"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    await client.patch(
        f"/api/admin/users/{target_id}/role",
        json={"role": "admin"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    async with app.state.session_factory() as session:
        result = await session.execute(select(AuditLog).where(AuditLog.action == "role_changed"))
        logs = result.scalars().all()

    assert len(logs) == 2
    old_states = sorted(log.old_state for log in logs)
    new_states = sorted(log.new_state for log in logs)
    assert old_states == ["instructor", "learner"]
    assert new_states == ["admin", "instructor"]
