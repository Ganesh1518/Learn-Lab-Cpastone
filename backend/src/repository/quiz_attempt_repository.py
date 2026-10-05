"""Data access for the quiz_attempts table. Depends on repository/db.py, repository/models.py,
types/. Append-only: exposes append() only, never update()/delete() —
specs/design/data-models.md §13.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import QuizAttempt


class QuizAttemptRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def append(
        self,
        *,
        quiz_id: uuid.UUID,
        learner_id: uuid.UUID,
        answers: dict[str, object],
        answers_fingerprint: str,
        score: int,
    ) -> tuple[QuizAttempt, bool]:
        """Inserts a quiz_attempts row, or returns the existing matching attempt if this exact
        `(quiz_id, learner_id, answers_fingerprint)` was already submitted (E4-S2 Notes:
        "identical submission requests return same attempt result (no duplicate attempt
        creation)"). UNIQUE(quiz_id, learner_id, answers_fingerprint) is the DB-level guarantee
        — a second identical submission hits the constraint, raising IntegrityError, which is
        caught here and resolved to the existing row rather than re-checked with a prior SELECT
        (same "constraint is the source of truth" pattern as LessonCompletionRepository.append()).
        A later submission with genuinely different answers has a different fingerprint and is
        never deduplicated, so multi-attempt is preserved.

        Returns (attempt, created) where created=False signals the idempotent-retry case.

        The insert runs inside a SAVEPOINT (begin_nested()) rather than flushing directly on the
        session: a full session.rollback() after a failed flush expires every ORM object already
        loaded in this request, causing a MissingGreenlet error the next time one of those
        expired attributes is touched (docs/knowledge-deposits.md "Idempotent Append-Only
        Inserts: Use SAVEPOINT, Not Session Rollback"). Rolling back only the SAVEPOINT undoes
        just this insert.
        """
        attempt = QuizAttempt(
            quiz_id=quiz_id,
            learner_id=learner_id,
            answers=answers,
            answers_fingerprint=answers_fingerprint,
            score=score,
        )
        try:
            async with self._session.begin_nested():
                self._session.add(attempt)
                await self._session.flush()
        except IntegrityError:
            existing = await self._get_by_fingerprint(
                quiz_id=quiz_id, learner_id=learner_id, answers_fingerprint=answers_fingerprint
            )
            if existing is None:
                # The constraint fired for some other reason than the duplicate we expected — an
                # invariant violation, not the expected idempotent-retry case. Re-raise rather
                # than silently returning None.
                raise
            return existing, False
        return attempt, True

    async def get_by_id(self, attempt_id: uuid.UUID) -> QuizAttempt | None:
        return await self._session.get(QuizAttempt, attempt_id)

    async def list_by_quiz_and_learner(
        self, *, quiz_id: uuid.UUID, learner_id: uuid.UUID
    ) -> list[QuizAttempt]:
        result = await self._session.execute(
            select(QuizAttempt)
            .where(QuizAttempt.quiz_id == quiz_id, QuizAttempt.learner_id == learner_id)
            .order_by(QuizAttempt.submitted_at.desc())
        )
        return list(result.scalars().all())

    async def get_best(self, *, quiz_id: uuid.UUID, learner_id: uuid.UUID) -> QuizAttempt | None:
        """Highest-scoring attempt for this learner+quiz (E4-S2 AC4); ties broken by earliest
        submission, matching data-models.md §8's documented `(quiz_id, learner_id, score DESC)`
        index."""
        result = await self._session.execute(
            select(QuizAttempt)
            .where(QuizAttempt.quiz_id == quiz_id, QuizAttempt.learner_id == learner_id)
            .order_by(QuizAttempt.score.desc(), QuizAttempt.submitted_at.asc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def _get_by_fingerprint(
        self, *, quiz_id: uuid.UUID, learner_id: uuid.UUID, answers_fingerprint: str
    ) -> QuizAttempt | None:
        result = await self._session.execute(
            select(QuizAttempt).where(
                QuizAttempt.quiz_id == quiz_id,
                QuizAttempt.learner_id == learner_id,
                QuizAttempt.answers_fingerprint == answers_fingerprint,
            )
        )
        return result.scalar_one_or_none()
