"""Data access for the quizzes table. Depends on repository/db.py, repository/models.py, types/."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import Question, Quiz


class QuizRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, *, lesson_id: uuid.UUID, title: str) -> Quiz:
        quiz = Quiz(lesson_id=lesson_id, title=title)
        self._session.add(quiz)
        await self._session.flush()
        return quiz

    async def get_by_id(self, quiz_id: uuid.UUID) -> Quiz | None:
        return await self._session.get(Quiz, quiz_id)

    async def get_by_lesson(self, lesson_id: uuid.UUID) -> Quiz | None:
        result = await self._session.execute(select(Quiz).where(Quiz.lesson_id == lesson_id))
        return result.scalar_one_or_none()

    async def count_questions(self, quiz_id: uuid.UUID) -> int:
        """question_count is derived (COUNT(*) over questions), not a stored column —
        specs/design/data-models.md §5."""
        result = await self._session.execute(
            select(func.count()).select_from(Question).where(Question.quiz_id == quiz_id)
        )
        return result.scalar_one()
