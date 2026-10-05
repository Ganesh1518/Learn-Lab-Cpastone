"""Course lifecycle state machine: DRAFT -> PUBLISHED -> UNPUBLISHED -> ARCHIVED (E2-S3).

One-way only, enforced here rather than a DB CHECK constraint, because the valid-transition
rule depends on the *current* row value and must emit an audit log entry atomically
(specs/design/data-models.md §2).
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.course_repository import CourseRepository
from src.repository.lesson_repository import LessonRepository
from src.repository.models import Course
from src.service.authorization_service import AuthenticatedActor, AuthorizationService
from src.types.enums import CourseState, Role
from src.types.errors import (
    CourseNotFoundException,
    CourseNotPublishableException,
    InvalidCourseStateTransitionException,
)

_VALID_TRANSITIONS: dict[CourseState, CourseState] = {
    CourseState.DRAFT: CourseState.PUBLISHED,
    CourseState.PUBLISHED: CourseState.UNPUBLISHED,
    CourseState.UNPUBLISHED: CourseState.ARCHIVED,
}

_ADMIN_ONLY_TARGETS = frozenset({CourseState.UNPUBLISHED, CourseState.ARCHIVED})

_ACTION_BY_TARGET_STATE = {
    CourseState.PUBLISHED: "published",
    CourseState.UNPUBLISHED: "unpublished",
    CourseState.ARCHIVED: "archived",
}


@dataclass(frozen=True)
class StateTransitionResult:
    course: Course
    old_state: CourseState
    action: str


class CourseStateService:
    def __init__(
        self, course_repository: CourseRepository, lesson_repository: LessonRepository
    ) -> None:
        self._course_repository = course_repository
        self._lesson_repository = lesson_repository

    async def transition(
        self, *, actor: AuthenticatedActor, course_id: uuid.UUID, target_state: CourseState
    ) -> StateTransitionResult:
        """E2-S3 AC1-AC5. PUBLISHED requires role=instructor (owner); UNPUBLISHED/ARCHIVED
        require role=admin (api-contracts.md PATCH /api/courses/{course_id}/state)."""
        course = await self._course_repository.get_by_id(course_id)
        if course is None:
            raise CourseNotFoundException()
        old_state = course.state

        if _VALID_TRANSITIONS.get(old_state) != target_state:
            raise InvalidCourseStateTransitionException()

        if target_state in _ADMIN_ONLY_TARGETS:
            AuthorizationService.require_role(actor, Role.ADMIN)
        else:
            AuthorizationService.require_strict_owner(actor, course.created_by)

        if target_state == CourseState.PUBLISHED:
            if not await self._lesson_repository.course_has_module_with_lesson(course_id):
                raise CourseNotPublishableException()

        updated = await self._course_repository.update_state(course_id, target_state)
        if updated is None:
            # The course existed moments ago (get_by_id above) but is gone now — an invariant
            # violation, not an expected "not found" input. `assert` would be stripped under
            # -O/PYTHONOPTIMIZE; raise explicitly so this fails loudly and deterministically.
            raise CourseNotFoundException()
        return StateTransitionResult(
            course=updated,
            old_state=old_state,
            action=_ACTION_BY_TARGET_STATE[target_state],
        )


def build_course_state_service(session: AsyncSession) -> CourseStateService:
    """Factory used by the API layer so routers depend on service/, never repository/ directly
    (specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere")."""
    return CourseStateService(CourseRepository(session), LessonRepository(session))
