"""Data access for the enrollments table. Depends on repository/db.py, repository/models.py,
types/. Append-only: exposes append() only, never update()/delete() —
specs/design/data-models.md §13.
"""

import uuid
from datetime import UTC, datetime
from typing import cast

from sqlalchemy import func, insert, literal, select
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import Course, Enrollment, User
from src.types.enums import CourseState


class EnrollmentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def append(self, *, learner_id: uuid.UUID, course_id: uuid.UUID) -> Enrollment | None:
        """Inserts an enrollment row iff the course is currently PUBLISHED. The state check and
        the write happen in a single INSERT...SELECT statement rather than a separate SELECT
        followed by an INSERT, so there is no `await` gap in which a concurrent course-state
        change could race between the check and the write (BRD: "course state checked
        transactionally when enrollment is created... must never create an enrollment for a
        course that is ultimately rejected").

        Returns None if the course is not PUBLISHED (or does not exist) — callers distinguish
        COURSE_NOT_FOUND from ENROLLMENT_NOT_ALLOWED with a follow-up read. May raise
        sqlalchemy.exc.IntegrityError if the learner is already enrolled in this course: the
        UNIQUE(learner_id, course_id) constraint is the source of truth for the
        duplicate-enrollment race, not a prior check-then-insert read.
        """
        new_id = uuid.uuid4()
        enrolled_at = datetime.now(UTC)
        select_stmt = select(
            literal(new_id), literal(learner_id), Course.id, literal(enrolled_at)
        ).where(Course.id == course_id, Course.state == CourseState.PUBLISHED)
        stmt = insert(Enrollment).from_select(
            ["id", "learner_id", "course_id", "enrolled_at"], select_stmt
        )
        result = cast("CursorResult[tuple[()]]", await self._session.execute(stmt))
        if result.rowcount == 0:
            return None
        await self._session.flush()
        return await self.get_by_id(new_id)

    async def get_by_id(self, enrollment_id: uuid.UUID) -> Enrollment | None:
        return await self._session.get(Enrollment, enrollment_id)

    async def get_by_learner_and_course(
        self, *, learner_id: uuid.UUID, course_id: uuid.UUID
    ) -> Enrollment | None:
        """Backs the quiz-attempt and quiz-questions enrollment checks (E4-S2 AC1; Group B gap
        fix for GET /quizzes/{id}/questions)."""
        result = await self._session.execute(
            select(Enrollment).where(
                Enrollment.learner_id == learner_id, Enrollment.course_id == course_id
            )
        )
        return result.scalar_one_or_none()

    async def count_all(self) -> int:
        """Backs GET /api/admin/analytics `total_enrollments` (E5-S2 AC3)."""
        result = await self._session.execute(select(func.count()).select_from(Enrollment))
        return result.scalar_one()

    async def list_by_course_with_learner(
        self, course_id: uuid.UUID
    ) -> list[tuple[Enrollment, User]]:
        """Backs GET /api/courses/{course_id}/learners (E3-S2 AC5)."""
        result = await self._session.execute(
            select(Enrollment, User)
            .join(User, Enrollment.learner_id == User.id)
            .where(Enrollment.course_id == course_id)
            .order_by(Enrollment.enrolled_at)
        )
        return [(row[0], row[1]) for row in result.all()]

    async def list_by_learner_with_course(
        self, learner_id: uuid.UUID
    ) -> list[tuple[Enrollment, Course]]:
        """Backs GET /api/learners/{learner_id}/progress (E1-S3 AC1 gap-fill,
        api-contracts.md "Learner Cross-Course View")."""
        result = await self._session.execute(
            select(Enrollment, Course)
            .join(Course, Enrollment.course_id == Course.id)
            .where(Enrollment.learner_id == learner_id)
            .order_by(Enrollment.enrolled_at)
        )
        return [(row[0], row[1]) for row in result.all()]
