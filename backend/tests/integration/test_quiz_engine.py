"""E4-S1: Create and Manage Quizzes with Questions."""

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import (
    add_lesson,
    add_module,
    create_draft_course,
    publish_course,
    seed_user_and_login,
)


async def _create_quiz(client: AsyncClient, token: str, course_id: str, lesson_id: str) -> str:
    response = await client.post(
        f"/api/courses/{course_id}/lessons/{lesson_id}/quiz",
        json={"title": "Python Basics Check"},
        headers={"Authorization": f"Bearer {token}"},
    )
    return str(response.json()["quiz_id"])


async def test_instructor_can_create_quiz(client: AsyncClient, app) -> None:
    """AC-E4-S1-1: POST .../quiz returns 201 with quiz_id."""
    token = await seed_user_and_login(
        app, client, email="instructor.q1@example.com", name="Q1", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    lesson_id = await add_lesson(client, token, course_id, module_id)

    response = await client.post(
        f"/api/courses/{course_id}/lessons/{lesson_id}/quiz",
        json={"title": "Python Basics Check"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    assert response.json()["quiz_id"]


async def test_instructor_can_add_mcq_question(client: AsyncClient, app) -> None:
    """AC-E4-S1-2: POST .../questions with type=MCQ returns 201 with question_id."""
    token = await seed_user_and_login(
        app, client, email="instructor.q2@example.com", name="Q2", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    lesson_id = await add_lesson(client, token, course_id, module_id)
    quiz_id = await _create_quiz(client, token, course_id, lesson_id)

    response = await client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "type": "MCQ",
            "text": "Which keyword defines a function?",
            "options": ["def", "func", "lambda", "fn"],
            "correct_answer": "A",
            "order": 1,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    assert response.json()["question_id"]


async def test_instructor_can_add_true_false_question(client: AsyncClient, app) -> None:
    """AC-E4-S1-3: POST .../questions with type=TRUE_FALSE returns 201."""
    token = await seed_user_and_login(
        app, client, email="instructor.q3@example.com", name="Q3", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    lesson_id = await add_lesson(client, token, course_id, module_id)
    quiz_id = await _create_quiz(client, token, course_id, lesson_id)

    response = await client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "type": "TRUE_FALSE",
            "text": "Python is dynamically typed.",
            "correct_answer": True,
            "order": 1,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201


async def test_questions_returned_sorted_by_order(client: AsyncClient, app) -> None:
    """AC-E4-S1-4: GET .../questions returns questions sorted by order ascending."""
    token = await seed_user_and_login(
        app, client, email="instructor.q4@example.com", name="Q4", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    lesson_id = await add_lesson(client, token, course_id, module_id)
    quiz_id = await _create_quiz(client, token, course_id, lesson_id)
    await client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={"type": "TRUE_FALSE", "text": "Second", "correct_answer": True, "order": 2},
        headers={"Authorization": f"Bearer {token}"},
    )
    await client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={"type": "TRUE_FALSE", "text": "First", "correct_answer": False, "order": 1},
        headers={"Authorization": f"Bearer {token}"},
    )

    response = await client.get(
        f"/api/quizzes/{quiz_id}/questions", headers={"Authorization": f"Bearer {token}"}
    )

    texts = [item["text"] for item in response.json()["items"]]
    assert texts == ["First", "Second"]


async def test_empty_quiz_has_zero_question_count(client: AsyncClient, app) -> None:
    """AC-E4-S1-5: GET /quizzes/{id} returns question_count=0 for an empty quiz."""
    token = await seed_user_and_login(
        app, client, email="instructor.q5@example.com", name="Q5", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    lesson_id = await add_lesson(client, token, course_id, module_id)
    quiz_id = await _create_quiz(client, token, course_id, lesson_id)

    response = await client.get(
        f"/api/quizzes/{quiz_id}", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.json()["question_count"] == 0


async def test_cannot_add_question_after_course_published(client: AsyncClient, app) -> None:
    """AC-E4-S1-6: POST .../questions on a quiz in a published course returns 409
    COURSE_NOT_EDITABLE."""
    token = await seed_user_and_login(
        app, client, email="instructor.q6@example.com", name="Q6", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    lesson_id = await add_lesson(client, token, course_id, module_id)
    quiz_id = await _create_quiz(client, token, course_id, lesson_id)
    await client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={"type": "TRUE_FALSE", "text": "Seed", "correct_answer": True, "order": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    await publish_course(client, token, course_id)

    response = await client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={"type": "TRUE_FALSE", "text": "Too late", "correct_answer": True, "order": 2},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "COURSE_NOT_EDITABLE"


async def test_correct_answer_never_returned_in_question_list(client: AsyncClient, app) -> None:
    """Notes: questions do NOT show correct answers until after submission."""
    token = await seed_user_and_login(
        app, client, email="instructor.q7@example.com", name="Q7", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    lesson_id = await add_lesson(client, token, course_id, module_id)
    quiz_id = await _create_quiz(client, token, course_id, lesson_id)
    await client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "type": "MCQ",
            "text": "Which keyword defines a function?",
            "options": ["def", "func", "lambda", "fn"],
            "correct_answer": "A",
            "order": 1,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    response = await client.get(
        f"/api/quizzes/{quiz_id}/questions", headers={"Authorization": f"Bearer {token}"}
    )

    assert "correct_answer" not in response.json()["items"][0]


async def test_invalid_question_type_rejected(client: AsyncClient, app) -> None:
    """api-contracts.md: type not in {MCQ, TRUE_FALSE} returns 400 INVALID_QUESTION_TYPE."""
    token = await seed_user_and_login(
        app, client, email="instructor.q8@example.com", name="Q8", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    lesson_id = await add_lesson(client, token, course_id, module_id)
    quiz_id = await _create_quiz(client, token, course_id, lesson_id)

    response = await client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={"type": "ESSAY", "text": "Explain recursion.", "correct_answer": "n/a", "order": 1},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_QUESTION_TYPE"
