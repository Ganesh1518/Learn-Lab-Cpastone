"""Learner enrollment in courses (E3-S2).

Depends on repository/, types/, config/, and progress_service (service-layer, one-directional —
progress_service does not import this module) for the progress-band derivation shared with
GET /api/courses/{course_id}/learners.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.course_repository import CourseRepository
from src.repository.enrollment_repository import EnrollmentRepository
from src.repository.lesson_repository import LessonRepository
from src.repository.models import Enrollment, User
from src.repository.progress_snapshot_repository import ProgressSnapshotRepository
from src.service.authorization_service import AuthenticatedActor, AuthorizationService
from src.service.progress_service import compute_progress_band
from src.types.enums import ProgressBand, Role
from src.types.errors import (
    CourseNotFoundException,
    DuplicateEnrollmentException,
    EnrollmentNotAllowedException,
    MissingFieldException,
)


@dataclass(frozen=True)
class LearnerProgressRow:
    learner: User
    enrollment: Enrollment
    current_progress_percentage: int
    progress_band: ProgressBand


class EnrollmentService:
    def __init__(
        self,
        course_repository: CourseRepository,
        enrollment_repository: EnrollmentRepository,
        lesson_repository: LessonRepository,
        progress_snapshot_repository: ProgressSnapshotRepository,
    ) -> None:
        self._course_repository = course_repository
        self._enrollment_repository = enrollment_repository
        self._lesson_repository = lesson_repository
        self._progress_snapshot_repository = progress_snapshot_repository

    async def enroll(self, *, actor: AuthenticatedActor, course_id: uuid.UUID | None) -> Enrollment:
        """E3-S2 AC1-AC4, AC6. Only PUBLISHED courses accept enrollment, enforced atomically at
        the point of insert (see EnrollmentRepository.append()); duplicates are rejected via the
        DB-level UNIQUE(learner_id, course_id) constraint, not a prior check-then-insert read."""
        AuthorizationService.require_role(actor, Role.LEARNER)
        if course_id is None:
            raise MissingFieldException("course_id")

        try:
            enrollment = await self._enrollment_repository.append(
                learner_id=actor.user_id, course_id=course_id
            )
        except IntegrityError as exc:
            raise DuplicateEnrollmentException() from exc

        if enrollment is None:
            course = await self._course_repository.get_by_id(course_id)
            if course is None:
                raise CourseNotFoundException()
            raise EnrollmentNotAllowedException()

        total_lessons = await self._lesson_repository.count_by_course(course_id)
        await self._progress_snapshot_repository.append(
            enrollment_id=enrollment.id,
            progress_percentage=0,
            completed_lessons=0,
            total_lessons=total_lessons,
        )
        return enrollment

    async def list_learners_for_course(
        self, *, actor: AuthenticatedActor, course_id: uuid.UUID
    ) -> list[LearnerProgressRow]:
        """E3-S2 AC5 / api-contracts.md `GET /api/courses/{course_id}/learners`. Auth: required,
        role=instructor (owner)."""
        course = await self._course_repository.get_by_id(course_id)
        if course is None:
            raise CourseNotFoundException()
        AuthorizationService.require_strict_owner(actor, course.created_by)

        rows = await self._enrollment_repository.list_by_course_with_learner(course_id)
        results: list[LearnerProgressRow] = []
        for enrollment, learner in rows:
            snapshot = await self._progress_snapshot_repository.get_latest_by_enrollment(
                enrollment.id
            )
            percentage = snapshot.progress_percentage if snapshot is not None else 0
            results.append(
                LearnerProgressRow(
                    learner=learner,
                    enrollment=enrollment,
                    current_progress_percentage=percentage,
                    progress_band=compute_progress_band(percentage),
                )
            )
        return results


def build_enrollment_service(session: AsyncSession) -> EnrollmentService:
    """Factory used by the API layer so routers depend on service/, never repository/ directly
    (specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere")."""
    return EnrollmentService(
        CourseRepository(session),
        EnrollmentRepository(session),
        LessonRepository(session),
        ProgressSnapshotRepository(session),
    )
