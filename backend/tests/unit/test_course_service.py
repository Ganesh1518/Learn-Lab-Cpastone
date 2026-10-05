"""Unit tests for CourseService covering branches not reachable through the HTTP-level
integration tests (tests/integration/test_course_creation.py, test_course_authoring.py)."""

import uuid

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.service.authorization_service import AuthenticatedActor
from src.service.course_service import build_course_service
from src.types.enums import Role
from src.types.errors import (
    CourseNotFoundException,
    ForbiddenResourceAccessException,
    MissingFieldException,
    ModuleNotFoundException,
    TitleTooShortException,
)


def _instructor() -> AuthenticatedActor:
    return AuthenticatedActor(user_id=uuid.uuid4(), email="i@example.com", role=Role.INSTRUCTOR)


async def test_create_course_rejects_short_title(session_factory: async_sessionmaker) -> None:
    """AC-E2-S1-3 adjacent: title < 3 chars raises TitleTooShortException."""
    async with session_factory() as session:
        service = build_course_service(session)
        with pytest.raises(TitleTooShortException):
            await service.create_course(
                actor=_instructor(), title="Hi", description="d", category="c"
            )


async def test_create_course_requires_description(session_factory: async_sessionmaker) -> None:
    async with session_factory() as session:
        service = build_course_service(session)
        with pytest.raises(MissingFieldException):
            await service.create_course(
                actor=_instructor(), title="Valid Title", description=None, category="c"
            )


async def test_add_module_on_nonexistent_course_raises_404(
    session_factory: async_sessionmaker,
) -> None:
    async with session_factory() as session:
        service = build_course_service(session)
        with pytest.raises(CourseNotFoundException):
            await service.add_module(
                actor=_instructor(), course_id=uuid.uuid4(), title="Module", order=1
            )


async def test_add_lesson_on_nonexistent_module_raises_404(
    session_factory: async_sessionmaker,
) -> None:
    async with session_factory() as session:
        service = build_course_service(session)
        actor = _instructor()
        course = await service.create_course(
            actor=actor, title="Valid Title", description="d", category="c"
        )

        with pytest.raises(ModuleNotFoundException):
            await service.add_lesson(
                actor=actor,
                course_id=course.id,
                module_id=uuid.uuid4(),
                title="Lesson",
                content="c",
                order=1,
            )


async def test_add_module_rejects_non_owner(session_factory: async_sessionmaker) -> None:
    async with session_factory() as session:
        service = build_course_service(session)
        owner = _instructor()
        course = await service.create_course(
            actor=owner, title="Valid Title", description="d", category="c"
        )

        with pytest.raises(ForbiddenResourceAccessException):
            await service.add_module(
                actor=_instructor(), course_id=course.id, title="Module", order=1
            )
