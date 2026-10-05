"""Unit tests for AnalyticsService (E5-S2): band aggregation and RBAC guard paths."""

import uuid

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.repository.course_repository import CourseRepository
from src.repository.enrollment_repository import EnrollmentRepository
from src.repository.progress_snapshot_repository import ProgressSnapshotRepository
from src.repository.user_repository import UserRepository
from src.service.analytics_service import AnalyticsService
from src.service.authorization_service import AuthenticatedActor
from src.types.enums import CourseState, Difficulty, Role
from src.types.errors import (
    AdminRoleRequiredException,
    CourseNotFoundException,
    ForbiddenResourceAccessException,
)


def _instructor(user_id: uuid.UUID | None = None) -> AuthenticatedActor:
    return AuthenticatedActor(
        user_id=user_id or uuid.uuid4(), email="i@example.com", role=Role.INSTRUCTOR
    )


def _admin() -> AuthenticatedActor:
    return AuthenticatedActor(user_id=uuid.uuid4(), email="a@example.com", role=Role.ADMIN)


async def _seed_course_with_learner_bands(
    session, *, instructor_id: uuid.UUID, percentages: list[int]
) -> uuid.UUID:
    """A PUBLISHED course with one enrollment + progress snapshot per percentage given."""
    course_repository = CourseRepository(session)
    enrollment_repository = EnrollmentRepository(session)
    snapshot_repository = ProgressSnapshotRepository(session)

    course = await course_repository.create(
        title="Analytics Course",
        description="d",
        category="c",
        difficulty=Difficulty.BEGINNER,
        created_by=instructor_id,
    )
    await course_repository.update_state(course.id, CourseState.PUBLISHED)

    for percentage in percentages:
        enrollment = await enrollment_repository.append(
            learner_id=uuid.uuid4(), course_id=course.id
        )
        assert enrollment is not None
        await snapshot_repository.append(
            enrollment_id=enrollment.id,
            progress_percentage=percentage,
            completed_lessons=percentage,
            total_lessons=100,
        )
    return course.id


async def test_course_analytics_buckets_learners_by_band(
    session_factory: async_sessionmaker,
) -> None:
    """AC-01: learner_count_by_band reflects each enrolled learner's latest snapshot."""
    async with session_factory() as session:
        instructor = _instructor()
        course_id = await _seed_course_with_learner_bands(
            session, instructor_id=instructor.user_id, percentages=[10, 30, 60, 90]
        )
        await session.commit()

        service = AnalyticsService(
            CourseRepository(session),
            EnrollmentRepository(session),
            ProgressSnapshotRepository(session),
            UserRepository(session),
        )

        bands = await service.get_course_analytics(actor=instructor, course_id=course_id)

    assert bands == {"0-25": 1, "25-50": 1, "50-75": 1, "75-100": 1}


async def test_course_analytics_rejects_non_owning_instructor(
    session_factory: async_sessionmaker,
) -> None:
    """api-contracts.md: 403 FORBIDDEN_RESOURCE_ACCESS if caller is not the owning instructor."""
    async with session_factory() as session:
        owner = _instructor()
        course_id = await _seed_course_with_learner_bands(
            session, instructor_id=owner.user_id, percentages=[50]
        )
        await session.commit()

        service = AnalyticsService(
            CourseRepository(session),
            EnrollmentRepository(session),
            ProgressSnapshotRepository(session),
            UserRepository(session),
        )
        other_instructor = _instructor()

        with pytest.raises(ForbiddenResourceAccessException):
            await service.get_course_analytics(actor=other_instructor, course_id=course_id)


async def test_course_analytics_rejects_admin_without_ownership(
    session_factory: async_sessionmaker,
) -> None:
    """api-contracts.md grants `GET /courses/{id}/analytics` to the owning instructor only — no
    admin bypass, unlike the self-or-admin pattern used elsewhere."""
    async with session_factory() as session:
        owner = _instructor()
        course_id = await _seed_course_with_learner_bands(
            session, instructor_id=owner.user_id, percentages=[50]
        )
        await session.commit()

        service = AnalyticsService(
            CourseRepository(session),
            EnrollmentRepository(session),
            ProgressSnapshotRepository(session),
            UserRepository(session),
        )

        with pytest.raises(ForbiddenResourceAccessException):
            await service.get_course_analytics(actor=_admin(), course_id=course_id)


async def test_course_analytics_raises_not_found_for_unknown_course(
    session_factory: async_sessionmaker,
) -> None:
    async with session_factory() as session:
        service = AnalyticsService(
            CourseRepository(session),
            EnrollmentRepository(session),
            ProgressSnapshotRepository(session),
            UserRepository(session),
        )

        with pytest.raises(CourseNotFoundException):
            await service.get_course_analytics(actor=_instructor(), course_id=uuid.uuid4())


async def test_admin_engagement_average_uses_integer_floor_division(
    session_factory: async_sessionmaker,
) -> None:
    """NFR-01: average_progress_percentage is deterministic integer floor division, same rule
    applied to quiz scores and per-course progress percentages elsewhere."""
    async with session_factory() as session:
        course_id = await _seed_course_with_learner_bands(
            session, instructor_id=uuid.uuid4(), percentages=[10, 20, 25]
        )
        await session.commit()
        assert course_id

        service = AnalyticsService(
            CourseRepository(session),
            EnrollmentRepository(session),
            ProgressSnapshotRepository(session),
            UserRepository(session),
        )

        result = await service.get_admin_engagement(actor=_admin())

    assert result.average_progress_percentage == 18  # (10+20+25)//3 = 18, not 18.33/18.3
    # 25 is within band "0-25" (0 inclusive upper boundary — data-models.md §9).
    assert result.learner_count_by_band == {"0-25": 3, "25-50": 0, "50-75": 0, "75-100": 0}


async def test_admin_engagement_zero_learners_has_zero_average(
    session_factory: async_sessionmaker,
) -> None:
    async with session_factory() as session:
        service = AnalyticsService(
            CourseRepository(session),
            EnrollmentRepository(session),
            ProgressSnapshotRepository(session),
            UserRepository(session),
        )

        result = await service.get_admin_engagement(actor=_admin())

    assert result.average_progress_percentage == 0
    assert result.learner_count_by_band == {"0-25": 0, "25-50": 0, "50-75": 0, "75-100": 0}


async def test_admin_analytics_rejects_non_admin(session_factory: async_sessionmaker) -> None:
    async with session_factory() as session:
        service = AnalyticsService(
            CourseRepository(session),
            EnrollmentRepository(session),
            ProgressSnapshotRepository(session),
            UserRepository(session),
        )

        with pytest.raises(AdminRoleRequiredException):
            await service.get_admin_analytics(actor=_instructor())
