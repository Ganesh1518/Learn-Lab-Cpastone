"""E3-S2: Learner Enrollment in Courses."""

import uuid

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import (
    build_published_course_with_lessons,
    create_draft_course,
    enroll_learner,
    seed_user_and_login,
)


async def _learner(app, client: AsyncClient, *, email: str = "learner.e1@example.com") -> str:
    return await seed_user_and_login(app, client, email=email, name="Learner", role=Role.LEARNER)


async def _instructor(app, client: AsyncClient, *, email: str = "instructor.e1@example.com") -> str:
    return await seed_user_and_login(
        app, client, email=email, name="Instructor", role=Role.INSTRUCTOR
    )


async def test_ac01_learner_can_enroll_in_published_course(client: AsyncClient, app) -> None:
    """AC-01: POST /api/enrollments with course_id returns 201 with enrollment_id, learner_id,
    course_id, enrolled_at."""
    instructor_token = await _instructor(app, client)
    learner_token = await _learner(app, client)
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )

    response = await client.post(
        "/api/enrollments",
        json={"course_id": course_id},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["enrollment_id"]
    assert body["course_id"] == course_id
    assert body["enrolled_at"]


async def test_ac02_duplicate_enrollment_rejected(client: AsyncClient, app) -> None:
    """AC-02: enrolling twice in the same course returns 409 DUPLICATE_ENROLLMENT."""
    instructor_token = await _instructor(app, client, email="instructor.e2@example.com")
    learner_token = await _learner(app, client, email="learner.e2@example.com")
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    await enroll_learner(client, learner_token, course_id)

    response = await client.post(
        "/api/enrollments",
        json={"course_id": course_id},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "DUPLICATE_ENROLLMENT"


async def test_ac03_only_published_courses_enrollable(client: AsyncClient, app) -> None:
    """AC-03: enrolling in a DRAFT course returns 409 ENROLLMENT_NOT_ALLOWED."""
    instructor_token = await _instructor(app, client, email="instructor.e3@example.com")
    learner_token = await _learner(app, client, email="learner.e3@example.com")
    draft_course_id = await create_draft_course(client, instructor_token)

    response = await client.post(
        "/api/enrollments",
        json={"course_id": draft_course_id},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ENROLLMENT_NOT_ALLOWED"


async def test_ac04_enrollment_creates_zero_percent_progress_snapshot(
    client: AsyncClient, app
) -> None:
    """AC-04: enrolling creates an initial progress_snapshot with progress_percentage=0."""
    instructor_token = await _instructor(app, client, email="instructor.e4@example.com")
    learner_token = await _learner(app, client, email="learner.e4@example.com")
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=4
    )
    enrollment_id = await enroll_learner(client, learner_token, course_id)

    response = await client.get(
        f"/api/enrollments/{enrollment_id}/progress",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["progress_percentage"] == 0
    assert body["completed_lessons"] == 0
    assert body["total_lessons"] == 4


async def test_ac05_instructor_sees_enrolled_learner(client: AsyncClient, app) -> None:
    """AC-05: GET /api/courses/{course_id}/learners includes the newly enrolled learner."""
    instructor_token = await _instructor(app, client, email="instructor.e5@example.com")
    learner_token = await _learner(app, client, email="learner.e5@example.com")
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    await enroll_learner(client, learner_token, course_id)

    response = await client.get(
        f"/api/courses/{course_id}/learners",
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["email"] == "learner.e5@example.com"
    assert items[0]["current_progress_percentage"] == 0
    assert items[0]["progress_band"] == "0-25"


async def test_only_learners_may_enroll(client: AsyncClient, app) -> None:
    """Notes: only learners (role=learner) can enroll; instructors cannot enroll."""
    instructor_token = await _instructor(app, client, email="instructor.e6@example.com")
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )

    response = await client.post(
        "/api/enrollments",
        json={"course_id": course_id},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_enroll_in_nonexistent_course_returns_404(client: AsyncClient, app) -> None:

    learner_token = await _learner(app, client, email="learner.e7@example.com")

    response = await client.post(
        "/api/enrollments",
        json={"course_id": str(uuid.uuid4())},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "COURSE_NOT_FOUND"


async def test_missing_course_id_returns_400(client: AsyncClient, app) -> None:
    learner_token = await _learner(app, client, email="learner.e9@example.com")

    response = await client.post(
        "/api/enrollments",
        json={},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "MISSING_FIELD"


async def test_list_learners_for_nonexistent_course_returns_404(client: AsyncClient, app) -> None:
    instructor_token = await _instructor(app, client, email="instructor.e10@example.com")

    response = await client.get(
        f"/api/courses/{uuid.uuid4()}/learners",
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "COURSE_NOT_FOUND"


async def test_non_owning_instructor_cannot_list_learners(client: AsyncClient, app) -> None:
    owning_instructor_token = await _instructor(app, client, email="instructor.e8a@example.com")
    other_instructor_token = await _instructor(app, client, email="instructor.e8b@example.com")
    course_id, _ = await build_published_course_with_lessons(
        client, owning_instructor_token, lesson_count=1
    )

    response = await client.get(
        f"/api/courses/{course_id}/learners",
        headers={"Authorization": f"Bearer {other_instructor_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"
