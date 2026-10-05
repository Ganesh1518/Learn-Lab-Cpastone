"""Data access for the lesson_completions table. Depends on repository/db.py,
repository/models.py, types/. Append-only: exposes append() only, never update()/delete() —
specs/design/data-models.md §13.
"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import Lesson, LessonCompletion, Module


class LessonCompletionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def append(
        self, *, learner_id: uuid.UUID, lesson_id: uuid.UUID
    ) -> tuple[LessonCompletion, bool]:
        """Inserts a lesson_completions row, or returns the existing one if the learner already
        completed this lesson. UNIQUE(learner_id, lesson_id) is the DB-level guarantee behind
        idempotent completion marking (E5-S1 AC2/AC6) — a second call hits the constraint,
        raising IntegrityError, which is caught here and resolved to the existing row rather
        than re-checked with a prior SELECT (same "constraint is the source of truth" pattern
        as EnrollmentRepository.append()).

        Returns (completion, created) where created=False signals the idempotent 200-OK case.

        The insert runs inside a SAVEPOINT (begin_nested()) rather than flushing directly on
        the session: a full session.rollback() after a failed flush expires every ORM object
        already loaded in this request (e.g. the caller's `enrollment`), causing a
        MissingGreenlet error the next time one of those expired attributes is touched. Rolling
        back only the SAVEPOINT undoes just this insert.
        """
        completion = LessonCompletion(learner_id=learner_id, lesson_id=lesson_id)
        try:
            async with self._session.begin_nested():
                self._session.add(completion)
                await self._session.flush()
        except IntegrityError:
            existing = await self._get_by_learner_and_lesson(
                learner_id=learner_id, lesson_id=lesson_id
            )
            if existing is None:
                # The constraint fired for some other reason than the duplicate we expected —
                # an invariant violation, not the expected idempotent-retry case. Re-raise
                # rather than silently returning None (see docs/knowledge-deposits.md — bare
                # assert / silent invariant violations are the recurring mistake to avoid).
                raise
            return existing, False
        return completion, True

    async def count_completed_in_course(
        self, *, learner_id: uuid.UUID, course_id: uuid.UUID
    ) -> int:
        """Total distinct lessons this learner has completed within the given course's
        modules — the numerator for progress_percentage (E5-S1 AC3)."""
        result = await self._session.execute(
            select(func.count())
            .select_from(LessonCompletion)
            .join(Lesson, LessonCompletion.lesson_id == Lesson.id)
            .join(Module, Lesson.module_id == Module.id)
            .where(Module.course_id == course_id, LessonCompletion.learner_id == learner_id)
        )
        return result.scalar_one()

    async def _get_by_learner_and_lesson(
        self, *, learner_id: uuid.UUID, lesson_id: uuid.UUID
    ) -> LessonCompletion | None:
        result = await self._session.execute(
            select(LessonCompletion).where(
                LessonCompletion.learner_id == learner_id,
                LessonCompletion.lesson_id == lesson_id,
            )
        )
        return result.scalar_one_or_none()
