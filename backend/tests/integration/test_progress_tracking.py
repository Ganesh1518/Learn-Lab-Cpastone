"""E5-S1: Mark Lessons Complete and Track Progress."""

import uuid

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import (
    build_published_course_with_lessons,
    enroll_learner,
    seed_user_and_login,
)


async def _learner(app, client: AsyncClient, *, email: str) -> str:
    return await seed_user_and_login(app, client, email=email, name="Learner", role=Role.LEARNER)


async def _instructor(app, client: AsyncClient, *, email: str) -> str:
    return await seed_user_and_login(
        app, client, email=email, name="Instructor", role=Role.INSTRUCTOR
    )


async def test_ac01_learner_can_mark_lesson_complete(client: AsyncClient, app) -> None:
    """AC-01: POST .../lessons/{id}/complete returns 201 with completion_id, learner_id,
    lesson_id, completed_at."""
    instructor_token = await _instructor(app, client, email="instructor.p1@example.com")
    learner_token = await _learner(app, client, email="learner.p1@example.com")
    course_id, lesson_ids = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    enrollment_id = await enroll_learner(client, learner_token, course_id)

    response = await client.post(
        f"/api/enrollments/{enrollment_id}/lessons/{lesson_ids[0]}/complete",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["completion_id"]
    assert body["lesson_id"] == lesson_ids[0]
    assert body["completed_at"]


async def test_ac02_idempotent_completion_marking(client: AsyncClient, app) -> None:
    """AC-02: marking the same lesson complete twice returns 200 on the second call, with the
    same completion_id (no duplicate row created)."""
    instructor_token = await _instructor(app, client, email="instructor.p2@example.com")
    learner_token = await _learner(app, client, email="learner.p2@example.com")
    course_id, lesson_ids = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    enrollment_id = await enroll_learner(client, learner_token, course_id)
    complete_url = f"/api/enrollments/{enrollment_id}/lessons/{lesson_ids[0]}/complete"

    first = await client.post(complete_url, headers={"Authorization": f"Bearer {learner_token}"})
    second = await client.post(complete_url, headers={"Authorization": f"Bearer {learner_token}"})

    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json()["completion_id"] == second.json()["completion_id"]


async def test_ac03_and_ac04_progress_computed_with_correct_band(client: AsyncClient, app) -> None:
    """AC-03: GET .../progress returns progress_percentage, progress_band, completed_lessons,
    total_lessons. AC-04: completing 3/10 lessons (30%) assigns progress_band=25-50."""
    instructor_token = await _instructor(app, client, email="instructor.p3@example.com")
    learner_token = await _learner(app, client, email="learner.p3@example.com")
    course_id, lesson_ids = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=10
    )
    enrollment_id = await enroll_learner(client, learner_token, course_id)

    for lesson_id in lesson_ids[:3]:
        await client.post(
            f"/api/enrollments/{enrollment_id}/lessons/{lesson_id}/complete",
            headers={"Authorization": f"Bearer {learner_token}"},
        )

    response = await client.get(
        f"/api/enrollments/{enrollment_id}/progress",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["completed_lessons"] == 3
    assert body["total_lessons"] == 10
    assert body["progress_percentage"] == 30
    assert body["progress_band"] == "25-50"


async def test_ac05_snapshot_prestored_not_recalculated_on_read(client: AsyncClient, app) -> None:
    """AC-05: completion writes a progress_snapshot synchronously; a plain GET immediately
    after reflects it without any extra write."""
    instructor_token = await _instructor(app, client, email="instructor.p4@example.com")
    learner_token = await _learner(app, client, email="learner.p4@example.com")
    course_id, lesson_ids = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=2
    )
    enrollment_id = await enroll_learner(client, learner_token, course_id)

    await client.post(
        f"/api/enrollments/{enrollment_id}/lessons/{lesson_ids[0]}/complete",
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    first_read = await client.get(
        f"/api/enrollments/{enrollment_id}/progress",
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    second_read = await client.get(
        f"/api/enrollments/{enrollment_id}/progress",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert (
        first_read.json()
        == second_read.json()
        == {
            "enrollment_id": enrollment_id,
            "progress_percentage": 50,
            "progress_band": "25-50",
            "completed_lessons": 1,
            "total_lessons": 2,
        }
    )


async def test_only_enrollment_owner_can_complete_lesson(client: AsyncClient, app) -> None:
    instructor_token = await _instructor(app, client, email="instructor.p5@example.com")
    owner_token = await _learner(app, client, email="learner.p5a@example.com")
    other_learner_token = await _learner(app, client, email="learner.p5b@example.com")
    course_id, lesson_ids = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    enrollment_id = await enroll_learner(client, owner_token, course_id)

    response = await client.post(
        f"/api/enrollments/{enrollment_id}/lessons/{lesson_ids[0]}/complete",
        headers={"Authorization": f"Bearer {other_learner_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_complete_nonexistent_lesson_returns_404(client: AsyncClient, app) -> None:
    instructor_token = await _instructor(app, client, email="instructor.p6@example.com")
    learner_token = await _learner(app, client, email="learner.p6@example.com")
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    enrollment_id = await enroll_learner(client, learner_token, course_id)

    response = await client.post(
        f"/api/enrollments/{enrollment_id}/lessons/{uuid.uuid4()}/complete",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "LESSON_NOT_FOUND"


async def test_get_progress_for_nonexistent_enrollment_returns_404(
    client: AsyncClient, app
) -> None:
    learner_token = await _learner(app, client, email="learner.p8@example.com")

    response = await client.get(
        f"/api/enrollments/{uuid.uuid4()}/progress",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ENROLLMENT_NOT_FOUND"


async def test_unrelated_caller_cannot_read_progress(client: AsyncClient, app) -> None:
    instructor_token = await _instructor(app, client, email="instructor.p9@example.com")
    other_instructor_token = await _instructor(app, client, email="instructor.p9b@example.com")
    learner_token = await _learner(app, client, email="learner.p9@example.com")
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    enrollment_id = await enroll_learner(client, learner_token, course_id)

    response = await client.get(
        f"/api/enrollments/{enrollment_id}/progress",
        headers={"Authorization": f"Bearer {other_instructor_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_cannot_complete_a_lesson_from_a_different_course(client: AsyncClient, app) -> None:
    instructor_token = await _instructor(app, client, email="instructor.p10@example.com")
    learner_token = await _learner(app, client, email="learner.p10@example.com")
    course_a_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    _, other_course_lesson_ids = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    enrollment_id = await enroll_learner(client, learner_token, course_a_id)

    response = await client.post(
        f"/api/enrollments/{enrollment_id}/lessons/{other_course_lesson_ids[0]}/complete",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "LESSON_NOT_FOUND"


async def test_owning_instructor_can_read_learner_progress(client: AsyncClient, app) -> None:
    """api-contracts.md: GET .../progress is also readable by the owning instructor/admin."""
    instructor_token = await _instructor(app, client, email="instructor.p7@example.com")
    learner_token = await _learner(app, client, email="learner.p7@example.com")
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    enrollment_id = await enroll_learner(client, learner_token, course_id)

    response = await client.get(
        f"/api/enrollments/{enrollment_id}/progress",
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    assert response.status_code == 200


async def test_learner_cross_course_progress_lists_every_enrollment(
    client: AsyncClient, app
) -> None:
    """api-contracts.md "Learner Cross-Course View": GET /api/learners/{id}/progress returns
    one item per enrollment with course_id, course_title, enrollment_id, progress_percentage,
    progress_band — gap-filled from the E1-S3 AC1 placeholder stub that always returned []."""
    instructor_token = await _instructor(app, client, email="instructor.p11@example.com")
    learner_token = await _learner(app, client, email="learner.p11@example.com")
    import jwt as pyjwt

    learner_id = pyjwt.decode(learner_token, options={"verify_signature": False})["user_id"]

    course_a_id, lesson_a_ids = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=4
    )
    course_b_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=2
    )
    enrollment_a_id = await enroll_learner(client, learner_token, course_a_id)
    enrollment_b_id = await enroll_learner(client, learner_token, course_b_id)

    await client.post(
        f"/api/enrollments/{enrollment_a_id}/lessons/{lesson_a_ids[0]}/complete",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    response = await client.get(
        f"/api/learners/{learner_id}/progress",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 200
    items = {item["enrollment_id"]: item for item in response.json()["items"]}
    assert set(items) == {enrollment_a_id, enrollment_b_id}
    assert items[enrollment_a_id]["course_id"] == course_a_id
    assert items[enrollment_a_id]["progress_percentage"] == 25
    assert items[enrollment_a_id]["progress_band"] == "0-25"
    assert items[enrollment_b_id]["progress_percentage"] == 0
    assert items[enrollment_b_id]["progress_band"] == "0-25"


async def test_admin_can_read_any_learner_cross_course_progress(client: AsyncClient, app) -> None:
    from src.types.enums import Role
    from tests.integration._course_helpers import seed_user_and_login

    instructor_token = await _instructor(app, client, email="instructor.p12@example.com")
    learner_token = await _learner(app, client, email="learner.p12@example.com")
    admin_token = await seed_user_and_login(
        app, client, email="admin.p12@example.com", name="Admin", role=Role.ADMIN
    )
    import jwt as pyjwt

    learner_id = pyjwt.decode(learner_token, options={"verify_signature": False})["user_id"]
    course_id, _ = await build_published_course_with_lessons(
        client, instructor_token, lesson_count=1
    )
    await enroll_learner(client, learner_token, course_id)

    response = await client.get(
        f"/api/learners/{learner_id}/progress",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
