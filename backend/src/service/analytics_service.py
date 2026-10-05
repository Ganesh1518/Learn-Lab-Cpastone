"""Instructor and admin analytics dashboards (E5-S2).

Depends on repository/, types/, config/, and progress_service (service-layer, for
compute_progress_band — the same banding rule E5-S1 uses). All figures are read directly from
pre-computed progress_snapshots rows, never recalculated from lesson_completions (E5-S2 Notes:
"all analytics use pre-computed snapshots; no on-demand calculation").
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.course_repository import CourseRepository
from src.repository.enrollment_repository import EnrollmentRepository
from src.repository.progress_snapshot_repository import ProgressSnapshotRepository
from src.repository.user_repository import UserRepository
from src.service.authorization_service import AuthenticatedActor, AuthorizationService
from src.service.progress_service import compute_progress_band
from src.types.enums import ProgressBand, Role
from src.types.errors import CourseNotFoundException


def _band_counts(percentages: list[int]) -> dict[str, int]:
    counts = {band.value: 0 for band in ProgressBand}
    for percentage in percentages:
        counts[compute_progress_band(percentage).value] += 1
    return counts


@dataclass(frozen=True)
class AdminAnalytics:
    total_enrollments: int
    total_courses: int
    total_learners: int
    total_instructors: int


@dataclass(frozen=True)
class EngagementAnalytics:
    average_progress_percentage: int
    learner_count_by_band: dict[str, int]


class AnalyticsService:
    def __init__(
        self,
        course_repository: CourseRepository,
        enrollment_repository: EnrollmentRepository,
        progress_snapshot_repository: ProgressSnapshotRepository,
        user_repository: UserRepository,
    ) -> None:
        self._course_repository = course_repository
        self._enrollment_repository = enrollment_repository
        self._progress_snapshot_repository = progress_snapshot_repository
        self._user_repository = user_repository

    async def get_course_analytics(
        self, *, actor: AuthenticatedActor, course_id: uuid.UUID
    ) -> dict[str, int]:
        """E5-S2 AC1. Auth: required, role=instructor (owner) — api-contracts.md does not grant
        admin a bypass here, unlike the self-or-admin pattern used elsewhere."""
        course = await self._course_repository.get_by_id(course_id)
        if course is None:
            raise CourseNotFoundException()
        AuthorizationService.require_strict_owner(actor, course.created_by)

        percentages = await self._progress_snapshot_repository.list_latest_percentages(
            course_id=course_id
        )
        return _band_counts(percentages)

    async def get_admin_analytics(self, *, actor: AuthenticatedActor) -> AdminAnalytics:
        """E5-S2 AC3."""
        AuthorizationService.require_admin(actor)
        return AdminAnalytics(
            total_enrollments=await self._enrollment_repository.count_all(),
            total_courses=await self._course_repository.count_all(),
            total_learners=await self._user_repository.count_by_role(Role.LEARNER),
            total_instructors=await self._user_repository.count_by_role(Role.INSTRUCTOR),
        )

    async def get_admin_engagement(self, *, actor: AuthenticatedActor) -> EngagementAnalytics:
        """E5-S2 AC4. `average_progress_percentage` uses integer floor division — the same
        deterministic-arithmetic rule (NFR-01) applied to quiz scores and progress percentages
        elsewhere, extended here rather than introducing a float for one aggregate field."""
        AuthorizationService.require_admin(actor)
        percentages = await self._progress_snapshot_repository.list_latest_percentages()
        average = sum(percentages) // len(percentages) if percentages else 0
        return EngagementAnalytics(
            average_progress_percentage=average, learner_count_by_band=_band_counts(percentages)
        )


def build_analytics_service(session: AsyncSession) -> AnalyticsService:
    """Factory used by the API layer so routers depend on service/, never repository/ directly
    (specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere")."""
    return AnalyticsService(
        CourseRepository(session),
        EnrollmentRepository(session),
        ProgressSnapshotRepository(session),
        UserRepository(session),
    )
