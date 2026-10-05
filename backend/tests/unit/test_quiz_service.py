"""Unit tests for QuizService's invariant-violation paths, where a lesson/module row that a
foreign key guarantees exists unexpectedly comes back None — same test-double pattern as
tests/unit/test_update_role.py's _VanishingUpdateRepository.
"""

import uuid

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.repository.course_repository import CourseRepository
from src.repository.enrollment_repository import EnrollmentRepository
from src.repository.lesson_repository import LessonRepository
from src.repository.models import Lesson, Module
from src.repository.module_repository import ModuleRepository
from src.repository.question_repository import QuestionRepository
from src.repository.quiz_repository import QuizRepository
from src.service.authorization_service import AuthenticatedActor
from src.service.quiz_service import QuizService
from src.types.enums import Difficulty, Role
from src.types.errors import LessonNotFoundException, ModuleNotFoundException


class _VanishingLessonRepository(LessonRepository):
    async def get_by_id(self, lesson_id: uuid.UUID) -> Lesson | None:
        return None


class _VanishingModuleRepository(ModuleRepository):
    async def get_by_id(self, module_id: uuid.UUID) -> Module | None:
        return None


def _instructor() -> AuthenticatedActor:
    return AuthenticatedActor(user_id=uuid.uuid4(), email="i@example.com", role=Role.INSTRUCTOR)


async def _seed_quiz(session: object, actor: AuthenticatedActor) -> uuid.UUID:
    course_repository = CourseRepository(session)  # type: ignore[arg-type]
    module_repository = ModuleRepository(session)  # type: ignore[arg-type]
    lesson_repository = LessonRepository(session)  # type: ignore[arg-type]
    quiz_repository = QuizRepository(session)  # type: ignore[arg-type]

    course = await course_repository.create(
        title="Valid Title",
        description="d",
        category="c",
        difficulty=Difficulty.BEGINNER,
        created_by=actor.user_id,
    )
    module = await module_repository.create(course_id=course.id, title="M1", order=1)
    lesson = await lesson_repository.create(module_id=module.id, title="L1", content="c", order=1)
    quiz = await quiz_repository.create(lesson_id=lesson.id, title="Quiz")
    return quiz.id


async def test_get_quiz_raises_explicit_error_when_lesson_unexpectedly_missing(
    session_factory: async_sessionmaker,
) -> None:
    """A quiz's lesson_id is FK-guaranteed to resolve in normal operation; if it unexpectedly
    doesn't, the service must fail loudly rather than crash on a None attribute access."""
    async with session_factory() as session:
        actor = _instructor()
        quiz_id = await _seed_quiz(session, actor)

        service = QuizService(
            CourseRepository(session),
            ModuleRepository(session),
            _VanishingLessonRepository(session),
            QuizRepository(session),
            QuestionRepository(session),
            EnrollmentRepository(session),
        )

        with pytest.raises(LessonNotFoundException):
            await service.get_quiz(actor=actor, quiz_id=quiz_id)


async def test_get_quiz_raises_explicit_error_when_module_unexpectedly_missing(
    session_factory: async_sessionmaker,
) -> None:
    """A lesson's module_id is FK-guaranteed to resolve in normal operation; if it unexpectedly
    doesn't, the service must fail loudly rather than crash on a None attribute access."""
    async with session_factory() as session:
        actor = _instructor()
        quiz_id = await _seed_quiz(session, actor)

        service = QuizService(
            CourseRepository(session),
            _VanishingModuleRepository(session),
            LessonRepository(session),
            QuizRepository(session),
            QuestionRepository(session),
            EnrollmentRepository(session),
        )

        with pytest.raises(ModuleNotFoundException):
            await service.get_quiz(actor=actor, quiz_id=quiz_id)
