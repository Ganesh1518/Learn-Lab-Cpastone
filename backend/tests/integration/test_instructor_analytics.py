"""E5-S2 AC1, AC2: instructor analytics dashboard, over the full HTTP stack."""

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import (
    build_published_course_with_lessons,
    enroll_learner,
    seed_user_and_login,
)


async def _instructor(app, client: AsyncClient, *, email: str) -> str:
    return await seed_user_and_login(
        app, client, email=email, name="Instructor", role=Role.INSTRUCTOR
    )


async def _learner(app, client: AsyncClient, *, email: str) -> str:
    return await seed_user_and_login(app, client, email=email, name="Learner", role=Role.LEARNER)


async def test_ac01_course_analytics_returns_learner_count_by_band(
    client: AsyncClient, app
) -> None:
    """AC-01: GET /api/courses/{course_id}/analytics returns learner_count_by_band."""
    instructor_token = await _instructor(app, client, email="instructor.an1@example.com")
    course_id, lesson_ids = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=4
    )

    first_learner = await _learner(app, client, email="learner.an1a@example.com")
    await enroll_learner(client, first_learner, course_id)
    second_learner = await _learner(app, client, email="learner.an1b@example.com")
    enrollment_id = await enroll_learner(client, second_learner, course_id)
    await client.post(
        f"/api/enrollments/{enrollment_id}/lessons/{lesson_ids[0]}/complete",
        headers={"Authorization": f"Bearer {second_learner}"},
    )

    response = await client.get(
        f"/api/courses/{course_id}/analytics",
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    assert response.status_code == 200
    bands = response.json()["learner_count_by_band"]
    assert bands["0-25"] == 2  # 0% and 25% (1/4 lessons) both fall in band 0-25


async def test_course_analytics_rejects_non_owning_instructor(client: AsyncClient, app) -> None:
    owner_token = await _instructor(app, client, email="instructor.an2@example.com")
    other_token = await _instructor(app, client, email="instructor.an2b@example.com")
    course_id, _ = await build_published_course_with_lessons(client, owner_token, lesson_count=1)

    response = await client.get(
        f"/api/courses/{course_id}/analytics",
        headers={"Authorization": f"Bearer {other_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_ac02_course_learners_endpoint_returns_progress_and_enrollment_date(
    client: AsyncClient, app
) -> None:
    """AC-02: GET /api/courses/{course_id}/learners returns email, name,
    current_progress_percentage, progress_band, enrollment_date per enrolled learner."""
    instructor_token = await _instructor(app, client, email="instructor.an3@example.com")
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    learner_token = await _learner(app, client, email="learner.an3@example.com")
    await enroll_learner(client, learner_token, course_id)

    response = await client.get(
        f"/api/courses/{course_id}/learners",
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["email"] == "learner.an3@example.com"
    assert item["current_progress_percentage"] == 0
    assert item["progress_band"] == "0-25"
    assert item["enrollment_date"]
