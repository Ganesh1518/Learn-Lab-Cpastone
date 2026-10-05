"""E2-S2: Add Modules and Lessons to Courses."""

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import (
    add_module,
    create_draft_course,
    publish_course,
    seed_user_and_login,
)


async def test_instructor_can_add_module(client: AsyncClient, app) -> None:
    """AC-E2-S2-1: POST .../modules returns 201 with module_id."""
    token = await seed_user_and_login(
        app, client, email="instructor.a1@example.com", name="A1", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)

    response = await client.post(
        f"/api/courses/{course_id}/modules",
        json={"title": "Getting Started", "order": 1},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    assert response.json()["module_id"]


async def test_instructor_can_add_lesson(client: AsyncClient, app) -> None:
    """AC-E2-S2-2: POST .../lessons returns 201 with lesson_id."""
    token = await seed_user_and_login(
        app, client, email="instructor.a2@example.com", name="A2", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)

    response = await client.post(
        f"/api/courses/{course_id}/modules/{module_id}/lessons",
        json={"title": "Installing Python", "content": "See https://python.org", "order": 1},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    assert response.json()["lesson_id"]


async def test_modules_returned_sorted_by_order(client: AsyncClient, app) -> None:
    """AC-E2-S2-3: GET .../modules returns modules sorted by order ascending."""
    token = await seed_user_and_login(
        app, client, email="instructor.a3@example.com", name="A3", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    await add_module(client, token, course_id, title="Second", order=2)
    await add_module(client, token, course_id, title="First", order=1)

    response = await client.get(
        f"/api/courses/{course_id}/modules", headers={"Authorization": f"Bearer {token}"}
    )

    titles = [item["title"] for item in response.json()["items"]]
    assert titles == ["First", "Second"]


async def test_lessons_returned_sorted_by_order(client: AsyncClient, app) -> None:
    """AC-E2-S2-4: GET .../lessons returns lessons sorted by order ascending."""
    token = await seed_user_and_login(
        app, client, email="instructor.a4@example.com", name="A4", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    await client.post(
        f"/api/courses/{course_id}/modules/{module_id}/lessons",
        json={"title": "Second", "content": "b", "order": 2},
        headers={"Authorization": f"Bearer {token}"},
    )
    await client.post(
        f"/api/courses/{course_id}/modules/{module_id}/lessons",
        json={"title": "First", "content": "a", "order": 1},
        headers={"Authorization": f"Bearer {token}"},
    )

    response = await client.get(
        f"/api/courses/{course_id}/modules/{module_id}/lessons",
        headers={"Authorization": f"Bearer {token}"},
    )

    titles = [item["title"] for item in response.json()["items"]]
    assert titles == ["First", "Second"]


async def test_lesson_content_returned_as_is_with_url(client: AsyncClient, app) -> None:
    """AC-E2-S2-5: lesson content accepts URL references and is returned unmodified."""
    token = await seed_user_and_login(
        app, client, email="instructor.a5@example.com", name="A5", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    content = "See https://python.org/downloads for the installer."

    response = await client.post(
        f"/api/courses/{course_id}/modules/{module_id}/lessons",
        json={"title": "Installing Python", "content": content, "order": 1},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.json()["content"] == content


async def test_cannot_add_module_to_published_course(client: AsyncClient, app) -> None:
    """AC-E2-S2-6: POST .../modules on a published course returns 409 COURSE_NOT_EDITABLE."""
    token = await seed_user_and_login(
        app, client, email="instructor.a6@example.com", name="A6", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    await client.post(
        f"/api/courses/{course_id}/modules/{module_id}/lessons",
        json={"title": "L1", "content": "c", "order": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    await publish_course(client, token, course_id)

    response = await client.post(
        f"/api/courses/{course_id}/modules",
        json={"title": "Too Late", "order": 2},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "COURSE_NOT_EDITABLE"


async def test_non_owning_instructor_cannot_add_module(client: AsyncClient, app) -> None:
    """Notes: only instructors who created the course can add modules/lessons."""
    owner_token = await seed_user_and_login(
        app, client, email="instructor.owner@example.com", name="Owner", role=Role.INSTRUCTOR
    )
    other_token = await seed_user_and_login(
        app, client, email="instructor.other@example.com", name="Other", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, owner_token)

    response = await client.post(
        f"/api/courses/{course_id}/modules",
        json={"title": "Intruder Module", "order": 1},
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"
