"""Data access for the lessons table. Depends on repository/db.py, repository/models.py, types/."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import Lesson, Module


class LessonRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, *, module_id: uuid.UUID, title: str, content: str, order: int) -> Lesson:
        lesson = Lesson(module_id=module_id, title=title, content=content, order=order)
        self._session.add(lesson)
        await self._session.flush()
        return lesson

    async def get_by_id(self, lesson_id: uuid.UUID) -> Lesson | None:
        return await self._session.get(Lesson, lesson_id)

    async def list_by_module(self, module_id: uuid.UUID) -> list[Lesson]:
        result = await self._session.execute(
            select(Lesson).where(Lesson.module_id == module_id).order_by(Lesson.order)
        )
        return list(result.scalars().all())

    async def course_has_module_with_lesson(self, course_id: uuid.UUID) -> bool:
        """Publish-readiness check (E2-S3 Notes): at least one module must have at least one
        lesson. A single query avoids N+1 lookups across a course's modules."""
        result = await self._session.execute(
            select(func.count())
            .select_from(Lesson)
            .join(Module, Lesson.module_id == Module.id)
            .where(Module.course_id == course_id)
        )
        return result.scalar_one() > 0
