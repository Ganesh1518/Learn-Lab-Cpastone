"""E2-S3: Course Lifecycle Management (DRAFT -> PUBLISHED -> UNPUBLISHED -> ARCHIVED)."""

from httpx import AsyncClient
from sqlalchemy import select

from src.repository.models import AuditLog
from src.types.enums import Role
from tests.integration._course_helpers import (
    build_publishable_course,
    create_draft_course,
    seed_user_and_login,
)


async def test_instructor_can_publish_draft_course(client: AsyncClient, app) -> None:
    """AC-E2-S3-1: PATCH .../state {state: PUBLISHED} from DRAFT returns 200 with updated state."""
    token = await seed_user_and_login(
        app, client, email="instructor.p1@example.com", name="P1", role=Role.INSTRUCTOR
    )
    course_id = await build_publishable_course(client, token)

    response = await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "PUBLISHED"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["state"] == "PUBLISHED"


async def test_admin_can_unpublish_published_course(client: AsyncClient, app) -> None:
    """AC-E2-S3-2: PATCH .../state {state: UNPUBLISHED} from PUBLISHED returns 200."""
    instructor_token = await seed_user_and_login(
        app, client, email="instructor.p2@example.com", name="P2", role=Role.INSTRUCTOR
    )
    admin_token = await seed_user_and_login(
        app, client, email="admin.p2@example.com", name="Admin P2", role=Role.ADMIN
    )
    course_id = await build_publishable_course(client, instructor_token)
    await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "PUBLISHED"},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    response = await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "UNPUBLISHED"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert response.json()["state"] == "UNPUBLISHED"


async def test_admin_can_archive_unpublished_course(client: AsyncClient, app) -> None:
    """AC-E2-S3-3: PATCH .../state {state: ARCHIVED} from UNPUBLISHED returns 200."""
    instructor_token = await seed_user_and_login(
        app, client, email="instructor.p3@example.com", name="P3", role=Role.INSTRUCTOR
    )
    admin_token = await seed_user_and_login(
        app, client, email="admin.p3@example.com", name="Admin P3", role=Role.ADMIN
    )
    course_id = await build_publishable_course(client, instructor_token)
    await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "PUBLISHED"},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )
    await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "UNPUBLISHED"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    response = await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "ARCHIVED"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    assert response.json()["state"] == "ARCHIVED"


async def test_cannot_skip_states(client: AsyncClient, app) -> None:
    """AC-E2-S3-4: DRAFT -> ARCHIVED (skipping PUBLISHED/UNPUBLISHED) returns 409
    INVALID_COURSE_STATE_TRANSITION."""
    admin_token = await seed_user_and_login(
        app, client, email="admin.p4@example.com", name="Admin P4", role=Role.ADMIN
    )
    instructor_token = await seed_user_and_login(
        app, client, email="instructor.p4@example.com", name="P4", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, instructor_token)

    response = await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "ARCHIVED"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INVALID_COURSE_STATE_TRANSITION"


async def test_no_reverse_transitions(client: AsyncClient, app) -> None:
    """AC-E2-S3-5: PUBLISHED -> DRAFT returns 409; transitions are one-way only."""
    instructor_token = await seed_user_and_login(
        app, client, email="instructor.p5@example.com", name="P5", role=Role.INSTRUCTOR
    )
    course_id = await build_publishable_course(client, instructor_token)
    await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "PUBLISHED"},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    response = await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "DRAFT"},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INVALID_COURSE_STATE_TRANSITION"


async def test_state_change_is_audit_logged(client: AsyncClient, app) -> None:
    """AC-E2-S3-6: state changes are audit-logged with old_state/new_state."""
    instructor_token = await seed_user_and_login(
        app, client, email="instructor.p6@example.com", name="P6", role=Role.INSTRUCTOR
    )
    course_id = await build_publishable_course(client, instructor_token)

    await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "PUBLISHED"},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    async with app.state.session_factory() as session:
        result = await session.execute(select(AuditLog).where(AuditLog.action == "published"))
        logs = result.scalars().all()

    assert len(logs) == 1
    assert logs[0].old_state == "DRAFT"
    assert logs[0].new_state == "PUBLISHED"


async def test_cannot_publish_course_without_modules_or_lessons(client: AsyncClient, app) -> None:
    """Notes: publication requires >=1 module with >=1 lesson; otherwise 409
    COURSE_NOT_PUBLISHABLE."""
    instructor_token = await seed_user_and_login(
        app, client, email="instructor.p7@example.com", name="P7", role=Role.INSTRUCTOR
    )
    course_id = await create_draft_course(client, instructor_token)

    response = await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "PUBLISHED"},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "COURSE_NOT_PUBLISHABLE"


async def test_instructor_cannot_unpublish_own_course(client: AsyncClient, app) -> None:
    """api-contracts.md: UNPUBLISHED/ARCHIVED transitions require role=admin, not the owning
    instructor."""
    instructor_token = await seed_user_and_login(
        app, client, email="instructor.p8@example.com", name="P8", role=Role.INSTRUCTOR
    )
    course_id = await build_publishable_course(client, instructor_token)
    await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "PUBLISHED"},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    response = await client.patch(
        f"/api/courses/{course_id}/state",
        json={"state": "UNPUBLISHED"},
        headers={"Authorization": f"Bearer {instructor_token}"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN_RESOURCE_ACCESS"
