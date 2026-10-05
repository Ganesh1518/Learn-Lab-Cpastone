"""Shared helpers for Group B (course authoring) integration tests. Not a test module itself —
pytest only collects files matching test_*.py, so this plain helper file is safe to import from
several test files without duplicating registration/login/course-creation boilerplate.
"""

from httpx import AsyncClient

from src.repository.user_repository import UserRepository
from src.service.auth_service import AuthService
from src.types.enums import Role

_PASSWORD = "correct-horse-battery"


async def register_and_login(client: AsyncClient, *, email: str, name: str) -> str:
    await client.post(
        "/api/auth/register", json={"email": email, "password": _PASSWORD, "name": name}
    )
    response = await client.post("/api/auth/login", json={"email": email, "password": _PASSWORD})
    return str(response.json()["access_token"])


async def seed_user_and_login(
    app, client: AsyncClient, *, email: str, name: str, role: Role
) -> str:
    """Seeds a user with a non-default role directly via the repository (there is no
    self-service instructor/admin signup path), then logs in over HTTP — same pattern as
    tests/integration/test_rbac.py's _seed_admin."""
    async with app.state.session_factory() as session:
        auth_service = AuthService(UserRepository(session))
        await auth_service.register(email=email, password=_PASSWORD, name=name, role=role)
        await session.commit()

    response = await client.post("/api/auth/login", json={"email": email, "password": _PASSWORD})
    return str(response.json()["access_token"])


async def create_draft_course(
    client: AsyncClient, token: str, *, title: str = "Intro to Python"
) -> str:
    response = await client.post(
        "/api/courses",
        json={
            "title": title,
            "description": "Learn the basics.",
            "category": "programming",
            "difficulty": "beginner",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    return str(response.json()["course_id"])


async def add_module(
    client: AsyncClient,
    token: str,
    course_id: str,
    *,
    title: str = "Getting Started",
    order: int = 1,
) -> str:
    response = await client.post(
        f"/api/courses/{course_id}/modules",
        json={"title": title, "order": order},
        headers={"Authorization": f"Bearer {token}"},
    )
    return str(response.json()["module_id"])


async def add_lesson(
    client: AsyncClient,
    token: str,
    course_id: str,
    module_id: str,
    *,
    title: str = "Installing Python",
    content: str = "See https://python.org/downloads",
    order: int = 1,
) -> str:
    response = await client.post(
        f"/api/courses/{course_id}/modules/{module_id}/lessons",
        json={"title": title, "content": content, "order": order},
        headers={"Authorization": f"Bearer {token}"},
    )
    return str(response.json()["lesson_id"])


async def build_publishable_course(client: AsyncClient, instructor_token: str) -> str:
    """A DRAFT course with >=1 module containing >=1 lesson — the minimum shape E2-S3 requires
    for PATCH .../state {state: PUBLISHED} to succeed."""
    course_id = await create_draft_course(client, instructor_token)
    module_id = await add_module(client, instructor_token, course_id)
    await add_lesson(client, instructor_token, course_id, module_id)
    return course_id


async def publish_course(client: AsyncClient, instructor_token: str, course_id: str) -> None:
    response = await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "PUBLISHED"},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )
    assert response.status_code == 200, response.text
