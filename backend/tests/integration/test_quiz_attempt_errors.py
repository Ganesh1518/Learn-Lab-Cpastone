"""E4-S2 error paths (NOT_ENROLLED, QUIZ_NOT_READY) and the Group B gap fix to
GET /api/quizzes/{quiz_id}/questions: that endpoint used to accept any authenticated caller for
a PUBLISHED course because enrollment did not exist yet when Group B was built (E3-S2 added
enrollment in Group C); it must now require real enrollment, course ownership, or admin.
"""

import uuid

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import enroll_learner, publish_course, seed_user_and_login
from tests.integration._quiz_attempt_helpers import build_mcq_quiz, build_quiz
from tests.integration._quiz_attempt_helpers import instructor as _instructor
from tests.integration._quiz_attempt_helpers import learner as _learner


async def test_learner_not_enrolled_is_rejected(client: AsyncClient, app) -> None:
    """api-contracts.md: 403 NOT_ENROLLED when the learner has no enrollment in the quiz's
    course."""
    instructor_token = await _instructor(app, client, email="instructor.qa9@example.com")
    learner_token = await _learner(app, client, email="learner.qa9@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)

    response = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_ids[0]: True}},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "NOT_ENROLLED"


async def test_quiz_with_no_questions_is_not_ready(client: AsyncClient, app) -> None:
    """api-contracts.md: 409 QUIZ_NOT_READY when the quiz has zero questions."""
    instructor_token = await _instructor(app, client, email="instructor.qa10@example.com")
    learner_token = await _learner(app, client, email="learner.qa10@example.com")
    course_id, quiz_id, _ = await build_quiz(client, instructor_token, question_count=0)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    response = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {}},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "QUIZ_NOT_READY"


async def test_group_b_gap_closed_non_enrolled_non_owner_non_admin_rejected(
    client: AsyncClient, app
) -> None:
    """Group B gap fix: a caller who is neither enrolled, the owning instructor, nor admin must
    now be rejected from a PUBLISHED course's quiz-questions listing."""
    instructor_token = await _instructor(app, client, email="instructor.qa11@example.com")
    outsider_token = await _learner(app, client, email="outsider.qa11@example.com")
    course_id, quiz_id, _ = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)

    response = await client.get(
        f"/api/quizzes/{quiz_id}/questions",
        headers={"Authorization": f"Bearer {outsider_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_group_b_gap_enrolled_learner_can_still_view_questions(
    client: AsyncClient, app
) -> None:
    """The gap fix must not regress the legitimate case: an enrolled learner can still view a
    PUBLISHED quiz's questions."""
    instructor_token = await _instructor(app, client, email="instructor.qa12@example.com")
    learner_token = await _learner(app, client, email="learner.qa12@example.com")
    course_id, quiz_id, _ = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    response = await client.get(
        f"/api/quizzes/{quiz_id}/questions",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


async def test_mcq_grading_branch(client: AsyncClient, app) -> None:
    """MCQ scoring compares the submitted option letter directly (not the TRUE_FALSE
    lowercase-string comparison) — a distinct branch from build_quiz()'s TRUE_FALSE-only
    questions."""
    instructor_token = await _instructor(app, client, email="instructor.qa14@example.com")
    learner_token = await _learner(app, client, email="learner.qa14@example.com")
    course_id, quiz_id, question_id = await build_mcq_quiz(client, instructor_token)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    response = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_id: "A"}},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 201
    assert response.json()["score"] == 100


async def test_malformed_answers_payload_is_missing_field(client: AsyncClient, app) -> None:
    """A non-object `answers` (e.g. a list) must reach the service layer as 400 MISSING_FIELD."""
    instructor_token = await _instructor(app, client, email="instructor.qa15@example.com")
    learner_token = await _learner(app, client, email="learner.qa15@example.com")
    course_id, quiz_id, _ = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    response = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": ["not", "a", "dict"]},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "MISSING_FIELD"


async def test_get_unknown_attempt_is_not_found(client: AsyncClient, app) -> None:
    instructor_token = await _instructor(app, client, email="instructor.qa16@example.com")
    learner_token = await _learner(app, client, email="learner.qa16@example.com")
    course_id, quiz_id, _ = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    response = await client.get(
        f"/api/quizzes/{quiz_id}/attempts/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ATTEMPT_NOT_FOUND"


async def test_get_attempt_rejects_unrelated_learner(client: AsyncClient, app) -> None:
    instructor_token = await _instructor(app, client, email="instructor.qa17@example.com")
    owner_token = await _learner(app, client, email="learner.qa17a@example.com")
    outsider_token = await _learner(app, client, email="learner.qa17b@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, owner_token, course_id)
    await enroll_learner(client, outsider_token, course_id)
    submit = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_ids[0]: True}},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    attempt_id = submit.json()["attempt_id"]

    response = await client.get(
        f"/api/quizzes/{quiz_id}/attempts/{attempt_id}",
        headers={"Authorization": f"Bearer {outsider_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_list_attempts_learner_cannot_request_another_learners_id(
    client: AsyncClient, app
) -> None:
    instructor_token = await _instructor(app, client, email="instructor.qa18@example.com")
    learner_token = await _learner(app, client, email="learner.qa18a@example.com")
    other_learner_token = await _learner(app, client, email="learner.qa18b@example.com")
    course_id, quiz_id, _ = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)
    other_enrollment = await client.post(
        "/api/enrollments",
        json={"course_id": course_id},
        headers={"Authorization": f"Bearer {other_learner_token}"},
    )
    other_learner_id = other_enrollment.json()["learner_id"]

    response = await client.get(
        f"/api/quizzes/{quiz_id}/attempts?learner_id={other_learner_id}",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_list_attempts_instructor_or_admin_must_pass_learner_id(
    client: AsyncClient, app
) -> None:
    instructor_token = await _instructor(app, client, email="instructor.qa19@example.com")
    course_id, quiz_id, _ = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)

    response = await client.get(
        f"/api/quizzes/{quiz_id}/attempts", headers={"Authorization": f"Bearer {instructor_token}"}
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "MISSING_FIELD"


async def test_list_attempts_rejects_non_owning_instructor(client: AsyncClient, app) -> None:
    owner_token = await _instructor(app, client, email="instructor.qa20a@example.com")
    other_instructor_token = await _instructor(app, client, email="instructor.qa20b@example.com")
    learner_token = await _learner(app, client, email="learner.qa20@example.com")
    course_id, quiz_id, _ = await build_quiz(client, owner_token, question_count=1)
    await publish_course(client, owner_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    response = await client.get(
        f"/api/quizzes/{quiz_id}/attempts?learner_id={uuid.uuid4()}",
        headers={"Authorization": f"Bearer {other_instructor_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_group_b_gap_owning_instructor_can_still_view_questions(
    client: AsyncClient, app
) -> None:
    """The gap fix must not regress the owning instructor's access, who is never enrolled."""
    instructor_token = await _instructor(app, client, email="instructor.qa13@example.com")
    course_id, quiz_id, _ = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)

    response = await client.get(
        f"/api/quizzes/{quiz_id}/questions",
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


async def test_admin_can_list_a_specific_learners_attempts(client: AsyncClient, app) -> None:
    """E4-S2 AC4: admin may pass `learner_id` to inspect a specific learner's attempt
    history — no ownership check applies to admin (unlike instructor)."""
    instructor_token = await _instructor(app, client, email="instructor.qa21@example.com")
    learner_token = await _learner(app, client, email="learner.qa21@example.com")
    admin_token = await seed_user_and_login(
        app, client, email="admin.qa21@example.com", name="Admin", role=Role.ADMIN
    )
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)
    enrollment = await client.post(
        "/api/enrollments",
        json={"course_id": course_id},
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    learner_id = enrollment.json()["learner_id"]
    await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_ids[0]: True}},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    response = await client.get(
        f"/api/quizzes/{quiz_id}/attempts?learner_id={learner_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
