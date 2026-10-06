"""Design-completion gap-fills not specified in api-contracts.md: an instructor's own
cross-state course list (GET /api/courses/mine) and a lesson-to-quiz lookup
(GET /api/lessons/{lesson_id}/quiz). Both mirror the visibility/ownership rules already
established for their nearest-specified siblings (GET /api/admin/courses and
GET /api/quizzes/{quiz_id} respectively) rather than inventing new rules.
"""

from httpx import AsyncClient

from src.types.enums import Role
from tests.integration._course_helpers import (
    add_lesson,
    add_module,
    create_draft_course,
    publish_course,
    seed_user_and_login,
)


async def _instructor(client: AsyncClient, app, *, email: str) -> str:
    return await seed_user_and_login(
        app, client, email=email, name="Instructor", role=Role.INSTRUCTOR
    )


async def test_mine_lists_own_courses_across_all_states(client: AsyncClient, app) -> None:
    token = await _instructor(client, app, email="instructor.mine1@example.com")
    draft_course_id = await create_draft_course(client, token, title="Draft Course")
    published_course_id = await create_draft_course(client, token, title="Published Course")
    module_id = await add_module(client, token, published_course_id)
    await add_lesson(client, token, published_course_id, module_id)
    await publish_course(client, token, published_course_id)

    response = await client.get("/api/courses/mine", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    states_by_id = {item["course_id"]: item["state"] for item in response.json()["items"]}
    assert states_by_id[draft_course_id] == "DRAFT"
    assert states_by_id[published_course_id] == "PUBLISHED"


async def test_mine_excludes_other_instructors_courses(client: AsyncClient, app) -> None:
    token_a = await _instructor(client, app, email="instructor.mine2a@example.com")
    token_b = await _instructor(client, app, email="instructor.mine2b@example.com")
    await create_draft_course(client, token_a, title="Instructor A's Course")

    response = await client.get("/api/courses/mine", headers={"Authorization": f"Bearer {token_b}"})

    assert response.status_code == 200
    assert response.json()["items"] == []


async def test_mine_requires_instructor_role(client: AsyncClient, app) -> None:
    learner_token = await seed_user_and_login(
        app, client, email="learner.mine3@example.com", name="Learner", role=Role.LEARNER
    )

    response = await client.get(
        "/api/courses/mine", headers={"Authorization": f"Bearer {learner_token}"}
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_mine_requires_authentication(client: AsyncClient) -> None:
    response = await client.get("/api/courses/mine")

    assert response.status_code == 401


async def test_get_quiz_by_lesson_id(client: AsyncClient, app) -> None:
    token = await _instructor(client, app, email="instructor.lq1@example.com")
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    lesson_id = await add_lesson(client, token, course_id, module_id)
    create_response = await client.post(
        f"/api/courses/{course_id}/lessons/{lesson_id}/quiz",
        json={"title": "Check"},
        headers={"Authorization": f"Bearer {token}"},
    )
    quiz_id = create_response.json()["quiz_id"]

    response = await client.get(
        f"/api/lessons/{lesson_id}/quiz", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["quiz_id"] == quiz_id
    assert body["lesson_id"] == lesson_id


async def test_get_quiz_by_lesson_id_404_when_lesson_has_no_quiz(client: AsyncClient, app) -> None:
    token = await _instructor(client, app, email="instructor.lq2@example.com")
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    lesson_id = await add_lesson(client, token, course_id, module_id)

    response = await client.get(
        f"/api/lessons/{lesson_id}/quiz", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "QUIZ_NOT_FOUND"


async def test_get_quiz_by_lesson_id_hides_draft_course_quiz_from_outsiders(
    client: AsyncClient, app
) -> None:
    owner_token = await _instructor(client, app, email="instructor.lq3@example.com")
    other_token = await _instructor(client, app, email="instructor.lq3b@example.com")
    course_id = await create_draft_course(client, owner_token)
    module_id = await add_module(client, owner_token, course_id)
    lesson_id = await add_lesson(client, owner_token, course_id, module_id)
    await client.post(
        f"/api/courses/{course_id}/lessons/{lesson_id}/quiz",
        json={"title": "Check"},
        headers={"Authorization": f"Bearer {owner_token}"},
    )

    response = await client.get(
        f"/api/lessons/{lesson_id}/quiz", headers={"Authorization": f"Bearer {other_token}"}
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"


async def test_get_quiz_by_lesson_id_published_course_is_public(client: AsyncClient, app) -> None:
    token = await _instructor(client, app, email="instructor.lq4@example.com")
    course_id = await create_draft_course(client, token)
    module_id = await add_module(client, token, course_id)
    lesson_id = await add_lesson(client, token, course_id, module_id)
    await client.post(
        f"/api/courses/{course_id}/lessons/{lesson_id}/quiz",
        json={"title": "Check"},
        headers={"Authorization": f"Bearer {token}"},
    )
    await publish_course(client, token, course_id)

    response = await client.get(f"/api/lessons/{lesson_id}/quiz")

    assert response.status_code == 200
