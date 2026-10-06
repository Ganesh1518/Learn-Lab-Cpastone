"""Lesson completion marking and progress tracking (E5-S1).

Depends on repository/, types/, config/. Ownership is re-validated here independently of the
API layer, per the same defense-in-depth pattern as AuthorizationService (E1-S3 AC5).
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.course_repository import CourseRepository
from src.repository.enrollment_repository import EnrollmentRepository
from src.repository.lesson_completion_repository import LessonCompletionRepository
from src.repository.lesson_repository import LessonRepository
from src.repository.models import LessonCompletion, ProgressSnapshot
from src.repository.module_repository import ModuleRepository
from src.repository.progress_snapshot_repository import ProgressSnapshotRepository
from src.service.authorization_service import AuthenticatedActor, AuthorizationService
from src.types.enums import ProgressBand, Role
from src.types.errors import (
    EnrollmentNotFoundException,
    ForbiddenResourceAccessException,
    LessonNotFoundException,
)


def compute_progress_percentage(completed_lessons: int, total_lessons: int) -> int:
    """NFR-01: deterministic integer arithmetic, no floating-point division — same
    `(numerator * 100) // denominator` pattern as quiz grading
    (docs/knowledge-deposits.md "Quiz Grading Determinism")."""
    if total_lessons == 0:
        return 0
    return (completed_lessons * 100) // total_lessons


def compute_progress_band(progress_percentage: int) -> ProgressBand:
    """specs/design/data-models.md §9: 0 and 1-25 both fall in band "0-25"."""
    if progress_percentage <= 25:
        return ProgressBand.BAND_0_25
    if progress_percentage <= 50:
        return ProgressBand.BAND_25_50
    if progress_percentage <= 75:
        return ProgressBand.BAND_50_75
    return ProgressBand.BAND_75_100


@dataclass(frozen=True)
class CompletionResult:
    completion: LessonCompletion
    created: bool


@dataclass(frozen=True)
class ProgressResult:
    snapshot: ProgressSnapshot
    progress_band: ProgressBand


@dataclass(frozen=True)
class LearnerCourseProgressRow:
    course_id: uuid.UUID
    course_title: str
    enrollment_id: uuid.UUID
    progress_percentage: int
    progress_band: ProgressBand


class ProgressService:
    def __init__(
        self,
        enrollment_repository: EnrollmentRepository,
        course_repository: CourseRepository,
        module_repository: ModuleRepository,
        lesson_repository: LessonRepository,
        lesson_completion_repository: LessonCompletionRepository,
        progress_snapshot_repository: ProgressSnapshotRepository,
    ) -> None:
        self._enrollment_repository = enrollment_repository
        self._course_repository = course_repository
        self._module_repository = module_repository
        self._lesson_repository = lesson_repository
        self._lesson_completion_repository = lesson_completion_repository
        self._progress_snapshot_repository = progress_snapshot_repository

    async def complete_lesson(
        self, *, actor: AuthenticatedActor, enrollment_id: uuid.UUID, lesson_id: uuid.UUID
    ) -> CompletionResult:
        """E5-S1 AC1, AC2, AC5, AC6."""
        enrollment = await self._enrollment_repository.get_by_id(enrollment_id)
        if enrollment is None:
            raise EnrollmentNotFoundException()
        AuthorizationService.require_strict_owner(actor, enrollment.learner_id)

        lesson = await self._lesson_repository.get_by_id(lesson_id)
        if lesson is None:
            raise LessonNotFoundException()
        module = await self._module_repository.get_by_id(lesson.module_id)
        if module is None or module.course_id != enrollment.course_id:
            # The lesson exists but is not part of this enrollment's course — treated as
            # not-found in this context, mirroring how QuizService scopes lesson/module/quiz
            # lookups to the owning course.
            raise LessonNotFoundException()

        completion, created = await self._lesson_completion_repository.append(
            learner_id=actor.user_id, lesson_id=lesson_id
        )

        total_lessons = await self._lesson_repository.count_by_course(enrollment.course_id)
        completed_lessons = await self._lesson_completion_repository.count_completed_in_course(
            learner_id=actor.user_id, course_id=enrollment.course_id
        )
        await self._progress_snapshot_repository.append(
            enrollment_id=enrollment.id,
            progress_percentage=compute_progress_percentage(completed_lessons, total_lessons),
            completed_lessons=completed_lessons,
            total_lessons=total_lessons,
        )
        return CompletionResult(completion=completion, created=created)

    async def get_progress(
        self, *, actor: AuthenticatedActor, enrollment_id: uuid.UUID
    ) -> ProgressResult:
        """E5-S1 AC3. Auth: learner (self, owner of enrollment) or owning instructor/admin
        (api-contracts.md)."""
        enrollment = await self._enrollment_repository.get_by_id(enrollment_id)
        if enrollment is None:
            raise EnrollmentNotFoundException()
        course = await self._course_repository.get_by_id(enrollment.course_id)
        if course is None:
            # FK guarantees a course row exists for every enrollment in normal operation — an
            # invariant violation, not an expected "not found" input (see
            # docs/knowledge-deposits.md "Bare assert for production invariants").
            raise EnrollmentNotFoundException()

        is_learner_self = actor.user_id == enrollment.learner_id
        is_owning_instructor = actor.role == Role.INSTRUCTOR and actor.user_id == course.created_by
        is_admin = actor.role == Role.ADMIN
        if not (is_learner_self or is_owning_instructor or is_admin):
            raise ForbiddenResourceAccessException()

        snapshot = await self._progress_snapshot_repository.get_latest_by_enrollment(enrollment_id)
        if snapshot is None:
            # enroll() always writes an initial snapshot in the same transaction (E3-S2 AC4) —
            # an invariant violation if one is ever missing, not an expected "not found" input.
            raise EnrollmentNotFoundException()
        return ProgressResult(
            snapshot=snapshot, progress_band=compute_progress_band(snapshot.progress_percentage)
        )

    async def list_learner_progress(self, learner_id: uuid.UUID) -> list[LearnerCourseProgressRow]:
        """api-contracts.md "Learner Cross-Course View" (GET /api/learners/{learner_id}/progress,
        E1-S3 AC1 gap-fill). Auth is enforced by the caller
        (AuthorizationService.require_self_or_admin) before this is invoked."""
        rows = await self._enrollment_repository.list_by_learner_with_course(learner_id)
        results: list[LearnerCourseProgressRow] = []
        for enrollment, course in rows:
            snapshot = await self._progress_snapshot_repository.get_latest_by_enrollment(
                enrollment.id
            )
            percentage = snapshot.progress_percentage if snapshot is not None else 0
            results.append(
                LearnerCourseProgressRow(
                    course_id=course.id,
                    course_title=course.title,
                    enrollment_id=enrollment.id,
                    progress_percentage=percentage,
                    progress_band=compute_progress_band(percentage),
                )
            )
        return results


def build_progress_service(session: AsyncSession) -> ProgressService:
    """Factory used by the API layer so routers depend on service/, never repository/ directly
    (specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere")."""
    return ProgressService(
        EnrollmentRepository(session),
        CourseRepository(session),
        ModuleRepository(session),
        LessonRepository(session),
        LessonCompletionRepository(session),
        ProgressSnapshotRepository(session),
    )
