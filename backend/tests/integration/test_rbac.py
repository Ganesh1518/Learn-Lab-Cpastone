"""Integration tests for RBAC enforcement across the full HTTP stack (E1-S3, NFR-04)."""

from httpx import AsyncClient

from src.repository.user_repository import UserRepository
from src.service.auth_service import AuthService
from src.types.enums import Role


async def _seed_admin(app, *, email: str, name: str) -> None:
    """Admin users have no self-service creation path in Group A (only a learner can
    register); tests seed one directly via the repository to exercise the admin-positive path."""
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


async def test_unauthenticated_request_returns_401(client: AsyncClient) -> None:
    """AC-E1-S3-4: GET without a bearer token returns 401 Unauthorized."""
    import uuid

    response = await client.get(f"/api/learners/{uuid.uuid4()}/progress")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


async def test_learner_cannot_access_other_learners_progress(client: AsyncClient) -> None:
    """AC-E1-S3-1: a learner requesting another learner's progress receives 403
    FORBIDDEN_RESOURCE_ACCESS."""
    token_a = await _register_and_login(client, email="learner.a@example.com", name="Learner A")
    await _register_and_login(client, email="learner.b@example.com", name="Learner B")

    login_b = await client.post(
        "/api/auth/login",
        json={"email": "learner.b@example.com", "password": "correct-horse-battery"},
    )
    import jwt as pyjwt

    learner_b_id = pyjwt.decode(
        login_b.json()["access_token"], options={"verify_signature": False}
    )["user_id"]

    response = await client.get(
        f"/api/learners/{learner_b_id}/progress",
        headers={"Authorization": f"Bearer {token_a}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_learner_can_access_own_progress(client: AsyncClient) -> None:
    """AC-E1-S3-1 (positive path): a learner accessing their own progress is allowed."""
    token = await _register_and_login(client, email="self.access@example.com", name="Self")
    import jwt as pyjwt

    learner_id = pyjwt.decode(token, options={"verify_signature": False})["user_id"]

    response = await client.get(
        f"/api/learners/{learner_id}/progress", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json() == {"items": []}


async def test_client_supplied_role_in_body_is_ignored(client: AsyncClient) -> None:
    """AC-E1-S3-3: role is read from the verified JWT only — a client-supplied role in the
    request body never grants elevated access."""
    token = await _register_and_login(client, email="spoofer@example.com", name="Spoofer")

    response = await client.post(
        "/api/admin/users",
        json={
            "email": "new.user@example.com",
            "password": "correct-horse-battery",
            "name": "New User",
            "role": "admin",
        },
        headers={"Authorization": f"Bearer {token}", "role": "admin"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ADMIN_ROLE_REQUIRED"


async def test_non_admin_cannot_create_users(client: AsyncClient) -> None:
    """AC-E1-S3-6: non-admin POSTing /admin/users receives 403 ADMIN_ROLE_REQUIRED."""
    token = await _register_and_login(client, email="plain.learner@example.com", name="Plain")

    response = await client.post(
        "/api/admin/users",
        json={
            "email": "another.user@example.com",
            "password": "correct-horse-battery",
            "name": "Another",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ADMIN_ROLE_REQUIRED"


async def test_non_admin_cannot_update_user_role(client: AsyncClient) -> None:
    """AC-E1-S3-6: non-admin PATCHing /admin/users/{id}/role receives 403 ADMIN_ROLE_REQUIRED."""
    import uuid

    token = await _register_and_login(client, email="role.changer@example.com", name="RC")

    response = await client.patch(
        f"/api/admin/users/{uuid.uuid4()}/role",
        json={"role": "admin"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ADMIN_ROLE_REQUIRED"


async def test_admin_can_create_user(client: AsyncClient, app) -> None:
    """AC-E1-S3-6 (positive path): an admin caller may POST /admin/users."""
    await _seed_admin(app, email="admin.one@example.com", name="Admin One")
    admin_login = await client.post(
        "/api/auth/login",
        json={"email": "admin.one@example.com", "password": "correct-horse-battery"},
    )
    admin_token = admin_login.json()["access_token"]

    response = await client.post(
        "/api/admin/users",
        json={
            "email": "instructor.new@example.com",
            "password": "correct-horse-battery",
            "name": "New Instructor",
            "role": "instructor",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 201
    assert response.json()["role"] == "instructor"


async def test_admin_can_update_user_role(client: AsyncClient, app) -> None:
    """AC-E1-S3-6 (positive path): an admin caller may PATCH /admin/users/{id}/role."""
    await _seed_admin(app, email="admin.two@example.com", name="Admin Two")
    admin_login = await client.post(
        "/api/auth/login",
        json={"email": "admin.two@example.com", "password": "correct-horse-battery"},
    )
    admin_token = admin_login.json()["access_token"]

    target_token = await _register_and_login(
        client, email="to.be.promoted@example.com", name="Promotee"
    )
    import jwt as pyjwt

    target_id = pyjwt.decode(target_token, options={"verify_signature": False})["user_id"]

    response = await client.patch(
        f"/api/admin/users/{target_id}/role",
        json={"role": "instructor"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert response.json()["role"] == "instructor"


async def test_admin_updating_nonexistent_user_role_returns_404(client: AsyncClient, app) -> None:
    import uuid

    await _seed_admin(app, email="admin.three@example.com", name="Admin Three")
    admin_login = await client.post(
        "/api/auth/login",
        json={"email": "admin.three@example.com", "password": "correct-horse-battery"},
    )
    admin_token = admin_login.json()["access_token"]

    response = await client.patch(
        f"/api/admin/users/{uuid.uuid4()}/role",
        json={"role": "instructor"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "USER_NOT_FOUND"
