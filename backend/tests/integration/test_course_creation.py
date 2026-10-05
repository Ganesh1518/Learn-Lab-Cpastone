"""E2-S1: Create Course with Metadata."""

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import register_and_login, seed_user_and_login


async def test_instructor_can_create_course(client: AsyncClient, app) -> None:
    """AC-E2-S1-1, AC-E2-S1-2, AC-E2-S1-6: POST /api/courses returns 201 with state=DRAFT and
    timestamps."""
    token = await seed_user_and_login(
        app, client, email="instructor.one@example.com", name="Ada", role=Role.INSTRUCTOR
    )

    response = await client.post(
        "/api/courses",
        json={
            "title": "Intro to Python",
            "description": "Learn Python basics.",
            "category": "programming",
            "difficulty": "beginner",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["state"] == "DRAFT"
    assert body["course_id"]
    assert body["created_at"]
    assert body["updated_at"]


async def test_difficulty_defaults_to_beginner(client: AsyncClient, app) -> None:
    """AC-E2-S1-4 / Notes: difficulty defaults to beginner if not specified."""
    token = await seed_user_and_login(
        app, client, email="instructor.two@example.com", name="Grace", role=Role.INSTRUCTOR
    )

    response = await client.post(
        "/api/courses",
        json={
            "title": "Intro to Algorithms",
            "description": "Learn the basics.",
            "category": "programming",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    assert response.json()["difficulty"] == "beginner"


async def test_missing_category_returns_400(client: AsyncClient, app) -> None:
    """AC-E2-S1-3: missing category returns 400 MISSING_FIELD."""
    token = await seed_user_and_login(
        app, client, email="instructor.three@example.com", name="Linus", role=Role.INSTRUCTOR
    )

    response = await client.post(
        "/api/courses",
        json={"title": "Intro to Rust", "description": "Learn Rust."},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "MISSING_FIELD"


async def test_learner_cannot_create_course(client: AsyncClient) -> None:
    """Notes: only role=instructor may create courses."""
    token = await register_and_login(client, email="learner.one@example.com", name="Learner")

    response = await client.post(
        "/api/courses",
        json={
            "title": "Intro to Python",
            "description": "Learn Python basics.",
            "category": "programming",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_course_created_by_set_to_authenticated_user(client: AsyncClient, app) -> None:
    """AC-E2-S1-5: created_by is set to the authenticated user's id."""
    import jwt as pyjwt

    token = await seed_user_and_login(
        app, client, email="instructor.four@example.com", name="Barbara", role=Role.INSTRUCTOR
    )
    instructor_id = pyjwt.decode(token, options={"verify_signature": False})["user_id"]

    response = await client.post(
        "/api/courses",
        json={
            "title": "Intro to C",
            "description": "Learn C basics.",
            "category": "programming",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.json()["created_by"] == instructor_id
