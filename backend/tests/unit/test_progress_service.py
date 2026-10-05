"""Unit tests for progress_service.py's pure computation functions and its invariant-violation
guard paths — same pattern as tests/unit/test_course_state_service.py.
"""

import uuid

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.repository.course_repository import CourseRepository
from src.repository.enrollment_repository import EnrollmentRepository
from src.repository.lesson_repository import LessonRepository
from src.repository.module_repository import ModuleRepository
from src.repository.progress_snapshot_repository import ProgressSnapshotRepository
from src.service.authorization_service import AuthenticatedActor
from src.service.progress_service import (
    ProgressService,
    compute_progress_band,
    compute_progress_percentage,
)
from src.types.enums import CourseState, Difficulty, ProgressBand, Role
from src.types.errors import EnrollmentNotFoundException


@pytest.mark.parametrize(
    ("completed", "total", "expected"),
    [
        (0, 10, 0),
        (3, 10, 30),
        (1, 3, 33),  # floor division, not rounding — NFR-01 determinism
        (0, 0, 0),
        (10, 10, 100),
    ],
)
def test_compute_progress_percentage_is_deterministic_integer_division(
    completed: int, total: int, expected: int
) -> None:
    assert compute_progress_percentage(completed, total) == expected


@pytest.mark.parametrize(
    ("percentage", "band"),
    [
        (0, ProgressBand.BAND_0_25),
        (25, ProgressBand.BAND_0_25),
        (26, ProgressBand.BAND_25_50),
        (50, ProgressBand.BAND_25_50),
        (51, ProgressBand.BAND_50_75),
        (75, ProgressBand.BAND_50_75),
        (76, ProgressBand.BAND_75_100),
        (100, ProgressBand.BAND_75_100),
    ],
)
def test_compute_progress_band_boundaries(percentage: int, band: ProgressBand) -> None:
    assert compute_progress_band(percentage) == band


def _learner() -> AuthenticatedActor:
    return AuthenticatedActor(user_id=uuid.uuid4(), email="l@example.com", role=Role.LEARNER)


async def test_get_progress_raises_when_snapshot_unexpectedly_missing(
    session_factory: async_sessionmaker,
) -> None:
    """enroll() always writes an initial snapshot in the same transaction (E3-S2 AC4) — if one
    is ever missing, this is an invariant violation that must fail loudly, not silently return
    an empty/zeroed response (docs/knowledge-deposits.md "Bare assert for production
    invariants")."""
    async with session_factory() as session:
        actor = _learner()
        course_repository = CourseRepository(session)
        enrollment_repository = EnrollmentRepository(session)

        course = await course_repository.create(
            title="Orphan Snapshot Course",
            description="d",
            category="c",
            difficulty=Difficulty.BEGINNER,
            created_by=uuid.uuid4(),
        )
        await course_repository.update_state(course.id, CourseState.PUBLISHED)
        enrollment = await enrollment_repository.append(
            learner_id=actor.user_id, course_id=course.id
        )
        assert enrollment is not None

        service = ProgressService(
            enrollment_repository,
            course_repository,
            ModuleRepository(session),
            LessonRepository(session),
            None,  # type: ignore[arg-type]
            ProgressSnapshotRepository(session),
        )

        with pytest.raises(EnrollmentNotFoundException):
            await service.get_progress(actor=actor, enrollment_id=enrollment.id)
