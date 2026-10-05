"""GET /api/courses/{course_id} — gap-filled endpoint documented in api-contracts.md §Courses
("GET /api/courses/{course_id}"), covering the visibility rule shared by E2-S1/E2-S3/E3-S1."""

import uuid

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import (
    build_publishable_course,
    create_draft_course,
    publish_course,
    seed_user_and_login,
)


async def test_owner_can_view_own_draft_course(client: AsyncClient, app) -> None:
    token = await seed_user_and_login(
        app, client, email="instructor.d1@example.com", name="D1", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)

    response = await client.get(
        f"/api/courses/{course_id}", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["state"] == "DRAFT"


async def test_anonymous_caller_cannot_view_draft_course(client: AsyncClient, app) -> None:
    token = await seed_user_and_login(
        app, client, email="instructor.d2@example.com", name="D2", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)

    response = await client.get(f"/api/courses/{course_id}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "COURSE_NOT_FOUND"


async def test_non_owner_cannot_view_draft_course(client: AsyncClient, app) -> None:
    owner_token = await seed_user_and_login(
        app, client, email="instructor.d3@example.com", name="D3", role=Role.INSTRUCTOR
    )
    other_token = await seed_user_and_login(
        app, client, email="instructor.d4@example.com", name="D4", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, owner_token)

    response = await client.get(
        f"/api/courses/{course_id}", headers={"Authorization": f"Bearer {other_token}"}
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_anonymous_caller_can_view_published_course(client: AsyncClient, app) -> None:
    token = await seed_user_and_login(
        app, client, email="instructor.d5@example.com", name="D5", role=Role.INSTRUCTOR
    )
    course_id = await build_publishable_course(client, token)
    await publish_course(client, token, course_id)

    response = await client.get(f"/api/courses/{course_id}")

    assert response.status_code == 200
    assert response.json()["state"] == "PUBLISHED"


async def test_nonexistent_course_returns_404(client: AsyncClient) -> None:
    response = await client.get(f"/api/courses/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "COURSE_NOT_FOUND"


async def test_invalid_difficulty_query_param_returns_400(client: AsyncClient) -> None:
    response = await client.get("/api/courses", params={"difficulty": "expert"})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_QUERY_PARAM"
