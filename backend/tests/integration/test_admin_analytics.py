"""E5-S2 AC3, AC4: admin system-wide analytics dashboards, over the full HTTP stack."""

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import (
    build_published_course_with_lessons,
    enroll_learner,
    seed_user_and_login,
)


async def _admin(app, client: AsyncClient, *, email: str) -> str:
    return await seed_user_and_login(app, client, email=email, name="Admin", role=Role.ADMIN)


async def _instructor(app, client: AsyncClient, *, email: str) -> str:
    return await seed_user_and_login(
        app, client, email=email, name="Instructor", role=Role.INSTRUCTOR
    )


async def _learner(app, client: AsyncClient, *, email: str) -> str:
    return await seed_user_and_login(app, client, email=email, name="Learner", role=Role.LEARNER)


async def test_ac03_admin_analytics_returns_system_totals(client: AsyncClient, app) -> None:
    """AC-03: GET /api/admin/analytics returns total_enrollments, total_courses,
    total_learners, total_instructors."""
    admin_token = await _admin(app, client, email="admin.an1@example.com")
    instructor_token = await _instructor(app, client, email="instructor.an4@example.com")
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    learner_token = await _learner(app, client, email="learner.an4@example.com")
    await enroll_learner(client, learner_token, course_id)

    response = await client.get(
        "/api/admin/analytics", headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total_enrollments"] >= 1
    assert body["total_courses"] >= 1
    assert body["total_learners"] >= 1
    assert body["total_instructors"] >= 1


async def test_admin_analytics_rejects_non_admin(client: AsyncClient, app) -> None:
    instructor_token = await _instructor(app, client, email="instructor.an5@example.com")

    response = await client.get(
        "/api/admin/analytics", headers={"Authorization": f"Bearer {instructor_token}"}
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ADMIN_ROLE_REQUIRED"


async def test_ac04_admin_engagement_returns_average_and_band_counts(
    client: AsyncClient, app
) -> None:
    """AC-04: GET /api/admin/analytics/engagement returns average_progress_percentage and
    learner_count_by_band, system-wide."""
    admin_token = await _admin(app, client, email="admin.an2@example.com")
    instructor_token = await _instructor(app, client, email="instructor.an6@example.com")
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    learner_token = await _learner(app, client, email="learner.an6@example.com")
    await enroll_learner(client, learner_token, course_id)

    response = await client.get(
        "/api/admin/analytics/engagement", headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    body = response.json()
    assert isinstance(body["average_progress_percentage"], int)
    assert body["learner_count_by_band"]["0-25"] >= 1
