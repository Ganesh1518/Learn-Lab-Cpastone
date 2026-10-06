"""Course authoring: create courses, add modules/lessons (E2-S1, E2-S2).

Depends on repository/, types/, config/. Ownership and editability are re-validated here
independently of the API layer, per the same defense-in-depth pattern as
AuthorizationService (E1-S3 AC5).
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.course_repository import CourseRepository
from src.repository.lesson_repository import LessonRepository
from src.repository.models import Course, Lesson, Module
from src.repository.module_repository import ModuleRepository
from src.service.authorization_service import AuthenticatedActor, AuthorizationService
from src.types.enums import CourseState, Difficulty, Role
from src.types.errors import (
    CourseNotEditableException,
    CourseNotFoundException,
    MissingFieldException,
    ModuleNotFoundException,
    TitleTooShortException,
)

_MIN_COURSE_TITLE_LENGTH = 3
_MIN_MODULE_TITLE_LENGTH = 2
_MIN_LESSON_TITLE_LENGTH = 2


@dataclass(frozen=True)
class ModuleWithCourse:
    module: Module
    course: Course


class CourseService:
    def __init__(
        self,
        course_repository: CourseRepository,
        module_repository: ModuleRepository,
        lesson_repository: LessonRepository,
    ) -> None:
        self._course_repository = course_repository
        self._module_repository = module_repository
        self._lesson_repository = lesson_repository

    async def create_course(
        self,
        *,
        actor: AuthenticatedActor,
        title: str | None,
        description: str | None,
        category: str | None,
        difficulty: Difficulty = Difficulty.BEGINNER,
    ) -> Course:
        """E2-S1 AC1-AC6."""
        AuthorizationService.require_role(actor, Role.INSTRUCTOR)
        if not title:
            raise MissingFieldException("title")
        if not description:
            raise MissingFieldException("description")
        if not category:
            raise MissingFieldException("category")
        if len(title) < _MIN_COURSE_TITLE_LENGTH:
            raise TitleTooShortException(_MIN_COURSE_TITLE_LENGTH)

        return await self._course_repository.create(
            title=title,
            description=description,
            category=category,
            difficulty=difficulty,
            created_by=actor.user_id,
        )

    async def get_course_for_actor(
        self, *, actor: AuthenticatedActor | None, course_id: uuid.UUID
    ) -> Course:
        """Public for PUBLISHED courses; owner/admin otherwise (mirrors every GET endpoint's
        visibility rule in api-contracts.md)."""
        course = await self._get_course_or_404(course_id)
        if course.state != CourseState.PUBLISHED:
            if actor is None:
                raise CourseNotFoundException()
            AuthorizationService.require_self_or_admin(actor, course.created_by)
        return course

    async def list_own_courses(self, *, actor: AuthenticatedActor) -> list[Course]:
        """GET /api/courses/mine — design-completion gap-fill: api-contracts.md specifies no
        instructor "my courses across all states" endpoint (only the admin-scoped
        GET /api/admin/courses), so this mirrors that same create-owned-by-self scoping."""
        AuthorizationService.require_role(actor, Role.INSTRUCTOR)
        return await self._course_repository.list_by_creator(actor.user_id)

    async def add_module(
        self,
        *,
        actor: AuthenticatedActor,
        course_id: uuid.UUID,
        title: str | None,
        order: int | None,
    ) -> Module:
        """E2-S2 AC1, AC3, AC6."""
        course = await self._get_course_or_404(course_id)
        AuthorizationService.require_strict_owner(actor, course.created_by)
        if not title:
            raise MissingFieldException("title")
        if order is None:
            raise MissingFieldException("order")
        if len(title) < _MIN_MODULE_TITLE_LENGTH:
            raise TitleTooShortException(_MIN_MODULE_TITLE_LENGTH)
        if course.state != CourseState.DRAFT:
            raise CourseNotEditableException()

        return await self._module_repository.create(course_id=course_id, title=title, order=order)

    async def list_modules(
        self, *, actor: AuthenticatedActor | None, course_id: uuid.UUID
    ) -> list[Module]:
        """E2-S2 AC3."""
        await self.get_course_for_actor(actor=actor, course_id=course_id)
        return await self._module_repository.list_by_course(course_id)

    async def add_lesson(
        self,
        *,
        actor: AuthenticatedActor,
        course_id: uuid.UUID,
        module_id: uuid.UUID,
        title: str | None,
        content: str | None,
        order: int | None,
    ) -> Lesson:
        """E2-S2 AC2, AC5, AC6."""
        module_with_course = await self._get_module_in_course_or_404(course_id, module_id)
        AuthorizationService.require_strict_owner(actor, module_with_course.course.created_by)
        if not title:
            raise MissingFieldException("title")
        if not content:
            raise MissingFieldException("content")
        if order is None:
            raise MissingFieldException("order")
        if len(title) < _MIN_LESSON_TITLE_LENGTH:
            raise TitleTooShortException(_MIN_LESSON_TITLE_LENGTH)
        if module_with_course.course.state != CourseState.DRAFT:
            raise CourseNotEditableException()

        return await self._lesson_repository.create(
            module_id=module_id, title=title, content=content, order=order
        )

    async def list_lessons(
        self, *, actor: AuthenticatedActor | None, course_id: uuid.UUID, module_id: uuid.UUID
    ) -> list[Lesson]:
        """E2-S2 AC4."""
        await self.get_course_for_actor(actor=actor, course_id=course_id)
        await self._get_module_in_course_or_404(course_id, module_id)
        return await self._lesson_repository.list_by_module(module_id)

    async def _get_course_or_404(self, course_id: uuid.UUID) -> Course:
        course = await self._course_repository.get_by_id(course_id)
        if course is None:
            raise CourseNotFoundException()
        return course

    async def _get_module_in_course_or_404(
        self, course_id: uuid.UUID, module_id: uuid.UUID
    ) -> ModuleWithCourse:
        course = await self._get_course_or_404(course_id)
        module = await self._module_repository.get_by_id(module_id)
        if module is None or module.course_id != course_id:
            raise ModuleNotFoundException()
        return ModuleWithCourse(module=module, course=course)


def build_course_service(session: AsyncSession) -> CourseService:
    """Factory used by the API layer so routers depend on service/, never repository/ directly
    (specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere")."""
    return CourseService(
        CourseRepository(session), ModuleRepository(session), LessonRepository(session)
    )
