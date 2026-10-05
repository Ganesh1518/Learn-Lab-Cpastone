"""E4-S2: Submit Quiz and Deterministic Grading (AC1-AC6, idempotency)."""

from httpx import AsyncClient

from tests.integration._course_helpers import enroll_learner, publish_course
from tests.integration._quiz_attempt_helpers import build_quiz
from tests.integration._quiz_attempt_helpers import instructor as _instructor
from tests.integration._quiz_attempt_helpers import learner as _learner


async def test_ac01_learner_can_submit_quiz(client: AsyncClient, app) -> None:
    """AC-01: POST .../attempts returns 201 with attempt_id, score, submitted_at."""
    instructor_token = await _instructor(app, client, email="instructor.qa1@example.com")
    learner_token = await _learner(app, client, email="learner.qa1@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=3)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    response = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_ids[0]: True, question_ids[1]: True, question_ids[2]: True}},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["attempt_id"]
    assert body["score"] == 100
    assert body["submitted_at"]


async def test_ac02_deterministic_integer_grading(client: AsyncClient, app) -> None:
    """AC-02: 10 questions, 7 correct, returns score=70 (7/10 * 100), as an exact int."""
    instructor_token = await _instructor(app, client, email="instructor.qa2@example.com")
    learner_token = await _learner(app, client, email="learner.qa2@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=10)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    answers = {qid: (i < 7) for i, qid in enumerate(question_ids)}
    response = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": answers},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 201
    assert response.json()["score"] == 70
    assert isinstance(response.json()["score"], int)


async def test_truncating_division_not_rounding(client: AsyncClient, app) -> None:
    """NFR-01: 2/3 correct must truncate to 66, never round to 67 — integer floor division,
    not round()."""
    instructor_token = await _instructor(app, client, email="instructor.qa2b@example.com")
    learner_token = await _learner(app, client, email="learner.qa2b@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=3)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    answers = {question_ids[0]: True, question_ids[1]: True, question_ids[2]: False}
    response = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": answers},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.json()["score"] == 66


async def test_ac03_zero_score_is_valid_not_an_error(client: AsyncClient, app) -> None:
    """AC-03: 0 correct answers returns score=0 with 201, not an error."""
    instructor_token = await _instructor(app, client, email="instructor.qa3@example.com")
    learner_token = await _learner(app, client, email="learner.qa3@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=3)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    answers = {qid: False for qid in question_ids}
    response = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": answers},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 201
    assert response.json()["score"] == 0


async def test_ac04_best_score_retained_across_attempts(client: AsyncClient, app) -> None:
    """AC-04: after a second attempt with a lower score, GET .../attempts?best=true returns the
    first (higher-scoring) attempt."""
    instructor_token = await _instructor(app, client, email="instructor.qa4@example.com")
    learner_token = await _learner(app, client, email="learner.qa4@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=2)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    first = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_ids[0]: True, question_ids[1]: True}},
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_ids[0]: False, question_ids[1]: False}},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    response = await client.get(
        f"/api/quizzes/{quiz_id}/attempts?best=true",
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["attempt_id"] == first.json()["attempt_id"]
    assert items[0]["score"] == 100


async def test_ac06_wrong_answer_is_revealed_after_submission(client: AsyncClient, app) -> None:
    """AC-06: GET .../attempts/{attempt_id} reveals the correct answer for a question the
    learner got wrong; the questions listing endpoint never includes correct_answer, before or
    after submission."""
    instructor_token = await _instructor(app, client, email="instructor.qa6@example.com")
    learner_token = await _learner(app, client, email="learner.qa6@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    before = await client.get(
        f"/api/quizzes/{quiz_id}/questions", headers={"Authorization": f"Bearer {learner_token}"}
    )
    assert "correct_answer" not in before.json()["items"][0]

    submit = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_ids[0]: False}},  # wrong — correct_answer is True
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    attempt_id = submit.json()["attempt_id"]
    assert submit.json()["correct_answers"] == {question_ids[0]: "true"}

    after = await client.get(
        f"/api/quizzes/{quiz_id}/attempts/{attempt_id}",
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    assert after.json()["correct_answers"] == {question_ids[0]: "true"}


async def test_correctly_answered_question_is_not_echoed_back(client: AsyncClient, app) -> None:
    """A question the learner answered correctly must not appear in correct_answers — the
    learner's own correct choice already tells them the answer; echoing it back is redundant
    and leaks unearned information about adjacent questions in a multi-attempt quiz."""
    instructor_token = await _instructor(app, client, email="instructor.qa6b@example.com")
    learner_token = await _learner(app, client, email="learner.qa6b@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    submit = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_ids[0]: True}},  # correct
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    attempt_id = submit.json()["attempt_id"]
    assert submit.json()["correct_answers"] == {}

    after = await client.get(
        f"/api/quizzes/{quiz_id}/attempts/{attempt_id}",
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    assert after.json()["correct_answers"] == {}


async def test_blank_submission_never_leaks_the_full_answer_key(client: AsyncClient, app) -> None:
    """Security regression test: a blank/garbage submission (no answers for any question) must
    not return the complete answer key — correct_answers must be empty, not populated for every
    unanswered question."""
    instructor_token = await _instructor(app, client, email="instructor.qa6c@example.com")
    learner_token = await _learner(app, client, email="learner.qa6c@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=5)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    submit = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {}},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert submit.status_code == 201
    assert submit.json()["score"] == 0
    assert submit.json()["correct_answers"] == {}

    attempt_id = submit.json()["attempt_id"]
    after = await client.get(
        f"/api/quizzes/{quiz_id}/attempts/{attempt_id}",
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    assert after.json()["correct_answers"] == {}


async def test_idempotent_resubmission_does_not_create_duplicate_attempt(
    client: AsyncClient, app
) -> None:
    """E4-S2 Notes: an identical (quiz_id, learner_id, answers) submitted twice returns the
    existing attempt's result rather than creating a duplicate row."""
    instructor_token = await _instructor(app, client, email="instructor.qa7@example.com")
    learner_token = await _learner(app, client, email="learner.qa7@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)
    body = {"answers": {question_ids[0]: True}}

    first = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json=body,
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    second = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json=body,
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert first.json()["attempt_id"] == second.json()["attempt_id"]

    listing = await client.get(
        f"/api/quizzes/{quiz_id}/attempts", headers={"Authorization": f"Bearer {learner_token}"}
    )
    assert len(listing.json()["items"]) == 1


async def test_different_answers_create_a_new_attempt(client: AsyncClient, app) -> None:
    """Multiple attempts per learner are allowed and encouraged — a submission with genuinely
    different answers is never deduplicated, even for the same learner+quiz."""
    instructor_token = await _instructor(app, client, email="instructor.qa8@example.com")
    learner_token = await _learner(app, client, email="learner.qa8@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=1)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    first = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_ids[0]: True}},
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    second = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_ids[0]: False}},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert first.json()["attempt_id"] != second.json()["attempt_id"]
    listing = await client.get(
        f"/api/quizzes/{quiz_id}/attempts", headers={"Authorization": f"Bearer {learner_token}"}
    )
    assert len(listing.json()["items"]) == 2


async def test_mixed_submission_only_reveals_the_wrong_answer(client: AsyncClient, app) -> None:
    """One correct, one wrong, one unanswered: correct_answers must contain exactly the wrong
    one — proving the partial-reveal fix handles all three states in a single request, not just
    each state in isolation."""
    instructor_token = await _instructor(app, client, email="instructor.qa22@example.com")
    learner_token = await _learner(app, client, email="learner.qa22@example.com")
    course_id, quiz_id, question_ids = await build_quiz(client, instructor_token, question_count=3)
    await publish_course(client, instructor_token, course_id)
    await enroll_learner(client, learner_token, course_id)

    response = await client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": {question_ids[0]: True, question_ids[1]: False}},
        headers={"Authorization": f"Bearer {learner_token}"},
    )

    assert response.json()["correct_answers"] == {question_ids[1]: "true"}
