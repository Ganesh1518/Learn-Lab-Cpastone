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
        return await self.count_by_course(course_id) > 0

    async def count_by_course(self, course_id: uuid.UUID) -> int:
        """Total lesson count across all of a course's modules — the denominator for
        progress_percentage (E5-S1 AC3). Safe to recompute on each read: a course's lessons are
        only editable while state=DRAFT, so the count is fixed once a course is PUBLISHED."""
        result = await self._session.execute(
            select(func.count())
            .select_from(Lesson)
            .join(Module, Lesson.module_id == Module.id)
            .where(Module.course_id == course_id)
        )
        return result.scalar_one()
