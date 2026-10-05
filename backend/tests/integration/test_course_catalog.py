"""E3-S1: Browse and Search Published Courses."""

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import (
    add_lesson,
    add_module,
    create_draft_course,
    publish_course,
    seed_user_and_login,
)


async def _publish_named_course(
    client: AsyncClient, token: str, *, title: str, category: str, difficulty: str
) -> str:
    response = await client.post(
        "/api/courses",
        json={
            "title": title,
            "description": f"Learn about {title}.",
            "category": category,
            "difficulty": difficulty,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    course_id = response.json()["course_id"]
    module_id = await add_module(client, token, course_id)
    await add_lesson(client, token, course_id, module_id)
    await publish_course(client, token, course_id)
    return course_id


async def test_catalog_lists_only_published_courses(client: AsyncClient, app) -> None:
    """AC-E3-S1-1, AC-E3-S1-6: GET /api/courses returns only PUBLISHED courses, no auth
    required."""
    token = await seed_user_and_login(
        app, client, email="instructor.c1@example.com", name="C1", role=Role.INSTRUCTOR
    )
    await _publish_named_course(
        client, token, title="Python Basics", category="programming", difficulty="beginner"
    )
    await create_draft_course(client, token, title="Unpublished Draft")

    response = await client.get("/api/courses")

    assert response.status_code == 200
    titles = [item["title"] for item in response.json()["items"]]
    assert "Python Basics" in titles
    assert "Unpublished Draft" not in titles


async def test_search_by_title_keyword_case_insensitive(client: AsyncClient, app) -> None:
    """AC-E3-S1-2: ?search=python matches title/description case-insensitively."""
    token = await seed_user_and_login(
        app, client, email="instructor.c2@example.com", name="C2", role=Role.INSTRUCTOR
    )
    await _publish_named_course(
        client, token, title="Python Basics", category="programming", difficulty="beginner"
    )
    await _publish_named_course(
        client, token, title="Rust Fundamentals", category="programming", difficulty="beginner"
    )

    response = await client.get("/api/courses", params={"search": "PYTHON"})

    titles = [item["title"] for item in response.json()["items"]]
    assert titles == ["Python Basics"]


async def test_filter_by_category(client: AsyncClient, app) -> None:
    """AC-E3-S1-3: ?category=programming returns only matching courses."""
    token = await seed_user_and_login(
        app, client, email="instructor.c3@example.com", name="C3", role=Role.INSTRUCTOR
    )
    await _publish_named_course(
        client, token, title="Python Basics", category="programming", difficulty="beginner"
    )
    await _publish_named_course(
        client, token, title="Oil Painting", category="art", difficulty="beginner"
    )

    response = await client.get("/api/courses", params={"category": "art"})

    titles = [item["title"] for item in response.json()["items"]]
    assert titles == ["Oil Painting"]


async def test_filter_by_difficulty(client: AsyncClient, app) -> None:
    """AC-E3-S1-4: ?difficulty=intermediate returns only matching courses."""
    token = await seed_user_and_login(
        app, client, email="instructor.c4@example.com", name="C4", role=Role.INSTRUCTOR
    )
    await _publish_named_course(
        client, token, title="Python Basics", category="programming", difficulty="beginner"
    )
    await _publish_named_course(
        client, token, title="Python Internals", category="programming", difficulty="intermediate"
    )

    response = await client.get("/api/courses", params={"difficulty": "intermediate"})

    titles = [item["title"] for item in response.json()["items"]]
    assert titles == ["Python Internals"]


async def test_pagination_returns_total_count(client: AsyncClient, app) -> None:
    """AC-E3-S1-5: ?page=2&limit=10 returns the second page with total_count."""
    token = await seed_user_and_login(
        app, client, email="instructor.c5@example.com", name="C5", role=Role.INSTRUCTOR
    )
    for i in range(12):
        await _publish_named_course(
            client, token, title=f"Course {i}", category="programming", difficulty="beginner"
        )

    page_one = await client.get("/api/courses", params={"page": 1, "limit": 10})
    page_two = await client.get("/api/courses", params={"page": 2, "limit": 10})

    assert page_one.json()["total_count"] == 12
    assert len(page_one.json()["items"]) == 10
    assert len(page_two.json()["items"]) == 2


async def test_unauthenticated_user_can_browse(client: AsyncClient) -> None:
    """Notes: unauthenticated users can browse the catalog."""
    response = await client.get("/api/courses")

    assert response.status_code == 200
