"""Data access for the questions table. Depends on repository/db.py, repository/models.py,
types/."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import Question
from src.types.enums import QuestionType


class QuestionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        *,
        quiz_id: uuid.UUID,
        type_: QuestionType,
        text: str,
        options: list[str] | None,
        correct_answer: str,
        order: int,
    ) -> Question:
        question = Question(
            quiz_id=quiz_id,
            type=type_,
            text=text,
            options=options,
            correct_answer=correct_answer,
            order=order,
        )
        self._session.add(question)
        await self._session.flush()
        return question

    async def list_by_quiz(self, quiz_id: uuid.UUID) -> list[Question]:
        result = await self._session.execute(
            select(Question).where(Question.quiz_id == quiz_id).order_by(Question.order)
        )
        return list(result.scalars().all())
