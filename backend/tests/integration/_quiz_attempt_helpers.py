"""Shared helpers for quiz-attempt integration tests (Group D). Not a test module itself — same
plain-helper convention as tests/integration/_course_helpers.py.
"""

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import add_lesson, add_module, create_draft_course
from tests.integration._course_helpers import seed_user_and_login as _seed_user_and_login


async def learner(app, client: AsyncClient, *, email: str) -> str:
    return await _seed_user_and_login(app, client, email=email, name="Learner", role=Role.LEARNER)


async def instructor(app, client: AsyncClient, *, email: str) -> str:
    return await _seed_user_and_login(
        app, client, email=email, name="Instructor", role=Role.INSTRUCTOR
    )


async def build_quiz(
    client: AsyncClient, instructor_token: str, *, question_count: int
) -> tuple[str, str, list[str]]:
    """A DRAFT course with one quiz of `question_count` TRUE_FALSE questions, each with
    correct_answer=True — answering with a chosen number of Trues gives exact control over the
    resulting score (AC2/AC3). Returns (course_id, quiz_id, question_ids); course is still DRAFT
    so the caller can publish when ready."""
    course_id = await create_draft_course(client, instructor_token)
    module_id = await add_module(client, instructor_token, course_id)
    lesson_id = await add_lesson(client, instructor_token, course_id, module_id)

    response = await client.post(
        f"/api/courses/{course_id}/lessons/{lesson_id}/quiz",
        json={"title": "Check"},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )
    quiz_id = response.json()["quiz_id"]

    question_ids = []
    for order in range(1, question_count + 1):
        response = await client.post(
            f"/api/quizzes/{quiz_id}/questions",
            json={
                "type": "TRUE_FALSE",
                "text": f"Question {order}",
                "correct_answer": True,
                "order": order,
            },
            headers={"Authorization": f"Bearer {instructor_token}"},
        )
        question_ids.append(response.json()["question_id"])

    return course_id, quiz_id, question_ids


async def build_mcq_quiz(client: AsyncClient, instructor_token: str) -> tuple[str, str, str]:
    """A DRAFT course with one quiz containing a single MCQ question (correct_answer="A") —
    exercises the MCQ grading branch, distinct from build_quiz()'s TRUE_FALSE-only questions.
    Returns (course_id, quiz_id, question_id)."""
    course_id = await create_draft_course(client, instructor_token)
    module_id = await add_module(client, instructor_token, course_id)
    lesson_id = await add_lesson(client, instructor_token, course_id, module_id)

    response = await client.post(
        f"/api/courses/{course_id}/lessons/{lesson_id}/quiz",
        json={"title": "Check"},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )
    quiz_id = response.json()["quiz_id"]

    response = await client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "type": "MCQ",
            "text": "Which keyword defines a function?",
            "options": ["def", "func", "lambda", "fn"],
            "correct_answer": "A",
            "order": 1,
        },
        headers={"Authorization": f"Bearer {instructor_token}"},
    )
    return course_id, quiz_id, response.json()["question_id"]
