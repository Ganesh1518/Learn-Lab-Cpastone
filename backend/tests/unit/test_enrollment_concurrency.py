"""Reproduces and guards against the duplicate-enrollment race: concurrent requests to enroll
the same learner in the same course must not both succeed.

test_concurrent_enrollment_attempts_only_one_succeeds uses a test double that genuinely yields
via asyncio.sleep(0) so concurrent EnrollmentService.enroll() calls interleave at the exact
point a real DB round-trip would — same pattern as
tests/unit/test_login_rate_limiting_concurrency.py's _YieldingUserRepository. A real
*concurrent* SQLite session test was deliberately avoided: aiosqlite + StaticPool share one
underlying DBAPI connection across all "logical" sessions, and genuinely concurrent writes
against it segfault-adjacent-fail with "Cannot operate on a closed database" — an
infrastructure limitation of the test harness, not something this test should be exercising.
test_enrollment_unique_constraint_rejects_a_second_insert instead verifies the real DB-level
UNIQUE(learner_id, course_id) constraint directly, sequentially.
"""

import asyncio
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.repository.course_repository import CourseRepository
from src.repository.enrollment_repository import EnrollmentRepository
from src.repository.lesson_repository import LessonRepository
from src.repository.models import Enrollment
from src.repository.progress_snapshot_repository import ProgressSnapshotRepository
from src.service.authorization_service import AuthenticatedActor
from src.service.enrollment_service import EnrollmentService
from src.types.enums import CourseState, Difficulty, Role
from src.types.errors import DuplicateEnrollmentException, EnrollmentNotAllowedException

CONCURRENT_ATTEMPTS = 10


class _YieldingEnrollmentRepository:
    """In-memory stand-in for EnrollmentRepository.append() that genuinely yields to the event
    loop (mirroring a real DB round-trip's I/O wait) before checking for a duplicate, so
    concurrent EnrollmentService.enroll() calls actually interleave instead of running to
    completion back-to-back within a single scheduler tick."""

    def __init__(self) -> None:
        self._rows: dict[tuple[uuid.UUID, uuid.UUID], Enrollment] = {}

    async def append(self, *, learner_id: uuid.UUID, course_id: uuid.UUID) -> Enrollment | None:
        """The single `await` below stands in for the one DB round-trip the real
        INSERT...SELECT statement makes; the check-and-insert itself is synchronous and
        therefore cannot be preempted mid-way (same reasoning as auth_service.py's
        `_LoginRateLimiter.check_and_reserve()` — a second `await` between the check and the
        write would reintroduce exactly the TOCTOU gap the real repository's single-statement
        design closes)."""
        await asyncio.sleep(0)
        key = (learner_id, course_id)
        if key in self._rows:
            raise IntegrityError(
                "INSERT INTO enrollments ...", {}, Exception("UNIQUE constraint failed")
            )
        enrollment = Enrollment(
            id=uuid.uuid4(),
            learner_id=learner_id,
            course_id=course_id,
            enrolled_at=datetime.now(UTC),
        )
        self._rows[key] = enrollment
        return enrollment


def _learner() -> AuthenticatedActor:
    return AuthenticatedActor(user_id=uuid.uuid4(), email="racer@example.com", role=Role.LEARNER)


async def test_concurrent_enrollment_attempts_only_one_succeeds(
    session_factory: async_sessionmaker,
) -> None:
    """BRD: "only one enrollment should succeed when two concurrent requests attempt to enroll
    the same learner in the same course" — enforced by the UNIQUE(learner_id, course_id)
    constraint being the source of truth, not a service-level check-then-insert read."""
    async with session_factory() as setup_session:
        course_repository = CourseRepository(setup_session)
        course = await course_repository.create(
            title="Race Course",
            description="d",
            category="c",
            difficulty=Difficulty.BEGINNER,
            created_by=uuid.uuid4(),
        )
        await course_repository.update_state(course.id, CourseState.PUBLISHED)
        await setup_session.commit()
        course_id = course.id

    actor = _learner()
    fake_enrollment_repository = _YieldingEnrollmentRepository()

    async def attempt() -> str:
        async with session_factory() as session:
            service = EnrollmentService(
                CourseRepository(session),
                fake_enrollment_repository,  # type: ignore[arg-type]
                LessonRepository(session),
                ProgressSnapshotRepository(session),
            )
            try:
                await service.enroll(actor=actor, course_id=course_id)
            except DuplicateEnrollmentException:
                return "duplicate"
            await session.commit()
            return "success"

    results = await asyncio.gather(*(attempt() for _ in range(CONCURRENT_ATTEMPTS)))

    assert results.count("success") == 1, (
        f"expected exactly one enrollment to succeed, got {results.count('success')} — the "
        "duplicate-enrollment race was not closed"
    )
    assert results.count("duplicate") == CONCURRENT_ATTEMPTS - 1


async def test_enrollment_unique_constraint_rejects_a_second_insert(
    session_factory: async_sessionmaker,
) -> None:
    """Verifies the real DB-level UNIQUE(learner_id, course_id) constraint — not just the
    service-layer exception mapping exercised by the fake-repository test above — is what
    actually prevents the duplicate, by calling the real EnrollmentRepository.append() twice in
    a row for the same learner/course pair."""
    async with session_factory() as session:
        course_repository = CourseRepository(session)
        course = await course_repository.create(
            title="Race Course 2",
            description="d",
            category="c",
            difficulty=Difficulty.BEGINNER,
            created_by=uuid.uuid4(),
        )
        await course_repository.update_state(course.id, CourseState.PUBLISHED)
        enrollment_repository = EnrollmentRepository(session)
        learner_id = uuid.uuid4()

        first = await enrollment_repository.append(learner_id=learner_id, course_id=course.id)
        assert first is not None

        with pytest.raises(IntegrityError):
            await enrollment_repository.append(learner_id=learner_id, course_id=course.id)


async def test_concurrent_enrollment_never_admits_an_unpublished_course(
    session_factory: async_sessionmaker,
) -> None:
    """BRD: "must never create an enrollment for a course that is ultimately rejected" — a DRAFT
    course must reject every concurrent attempt. Exercised against the real EnrollmentRepository
    and a real (shared, read-only-for-this-course) SQLite session: no row is ever inserted here,
    so this does not hit the concurrent-write fragility noted at the top of this file."""
    async with session_factory() as setup_session:
        course_repository = CourseRepository(setup_session)
        course = await course_repository.create(
            title="Still Draft",
            description="d",
            category="c",
            difficulty=Difficulty.BEGINNER,
            created_by=uuid.uuid4(),
        )
        await setup_session.commit()
        course_id = course.id

    async def attempt() -> str:
        async with session_factory() as session:
            actor = AuthenticatedActor(
                user_id=uuid.uuid4(), email=f"{uuid.uuid4()}@example.com", role=Role.LEARNER
            )
            service = EnrollmentService(
                CourseRepository(session),
                EnrollmentRepository(session),
                LessonRepository(session),
                ProgressSnapshotRepository(session),
            )
            try:
                await service.enroll(actor=actor, course_id=course_id)
            except EnrollmentNotAllowedException:
                return "not_allowed"
            await session.commit()
            return "success"

    results = await asyncio.gather(*(attempt() for _ in range(CONCURRENT_ATTEMPTS)))

    assert "success" not in results
    assert results.count("not_allowed") == CONCURRENT_ATTEMPTS
