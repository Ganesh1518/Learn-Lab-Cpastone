"""Unit tests for CourseStateService's invariant-violation path, where the repository's
update_state() unexpectedly returns None after get_by_id() just found the course — same pattern
as tests/unit/test_update_role.py's _VanishingUpdateRepository.
"""

import uuid

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.repository.course_repository import CourseRepository
from src.repository.lesson_repository import LessonRepository
from src.repository.models import Course
from src.repository.module_repository import ModuleRepository
from src.service.authorization_service import AuthenticatedActor
from src.service.course_state_service import CourseStateService
from src.types.enums import CourseState, Difficulty, Role
from src.types.errors import CourseNotFoundException


class _VanishingCourseRepository(CourseRepository):
    """Simulates the course existing at get_by_id time but update_state() unexpectedly
    returning None — an invariant violation this codebase has no real code path to trigger
    today, but which must still fail loudly rather than silently wrapping None in a
    StateTransitionResult."""

    async def update_state(self, course_id: uuid.UUID, state: CourseState) -> Course | None:
        return None


def _instructor() -> AuthenticatedActor:
    return AuthenticatedActor(user_id=uuid.uuid4(), email="i@example.com", role=Role.INSTRUCTOR)


async def test_transition_raises_explicit_error_when_update_unexpectedly_returns_none(
    session_factory: async_sessionmaker,
) -> None:
    async with session_factory() as session:
        actor = _instructor()
        course_repository = _VanishingCourseRepository(session)
        module_repository = ModuleRepository(session)
        lesson_repository = LessonRepository(session)

        course = await course_repository.create(
            title="Valid Title",
            description="d",
            category="c",
            difficulty=Difficulty.BEGINNER,
            created_by=actor.user_id,
        )
        module = await module_repository.create(course_id=course.id, title="M1", order=1)
        await lesson_repository.create(module_id=module.id, title="L1", content="c", order=1)

        service = CourseStateService(course_repository, lesson_repository)

        with pytest.raises(CourseNotFoundException):
            await service.transition(
                actor=actor, course_id=course.id, target_state=CourseState.PUBLISHED
            )
