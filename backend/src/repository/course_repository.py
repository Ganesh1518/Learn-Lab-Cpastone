"""Data access for the courses table. Depends on repository/db.py, repository/models.py, types/."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import Course, User
from src.types.enums import CourseState, Difficulty


class CourseRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        *,
        title: str,
        description: str,
        category: str,
        difficulty: Difficulty,
        created_by: uuid.UUID,
    ) -> Course:
        course = Course(
            title=title,
            description=description,
            category=category,
            difficulty=difficulty,
            created_by=created_by,
        )
        self._session.add(course)
        await self._session.flush()
        return course

    async def get_by_id(self, course_id: uuid.UUID) -> Course | None:
        return await self._session.get(Course, course_id)

    async def count_all(self) -> int:
        """Backs GET /api/admin/analytics `total_courses` (E5-S2 AC3)."""
        result = await self._session.execute(select(func.count()).select_from(Course))
        return result.scalar_one()

    async def list_by_creator(self, created_by: uuid.UUID) -> list[Course]:
        """Backs GET /api/courses/mine — an instructor's own courses across every state
        (DRAFT/PUBLISHED/UNPUBLISHED/ARCHIVED), unlike search_published() which is scoped to
        PUBLISHED only. Design-completion gap-fill: api-contracts.md specifies no instructor
        "my courses" endpoint, only the admin-scoped GET /api/admin/courses."""
        result = await self._session.execute(
            select(Course).where(Course.created_by == created_by).order_by(Course.created_at.desc())
        )
        return list(result.scalars().all())

    async def update_state(self, course_id: uuid.UUID, state: CourseState) -> Course | None:
        course = await self.get_by_id(course_id)
        if course is None:
            return None
        course.state = state
        await self._session.flush()
        return course

    async def search_published(
        self,
        *,
        search: str | None,
        category: str | None,
        difficulty: Difficulty | None,
        offset: int,
        limit: int,
    ) -> tuple[list[tuple[Course, str]], int]:
        """Returns (course, instructor_name) pairs for state=PUBLISHED courses matching the
        given filters, plus the total match count (for pagination)."""
        conditions = [Course.state == CourseState.PUBLISHED]
        if search:
            pattern = f"%{search.lower()}%"
            conditions.append(
                or_(
                    func.lower(Course.title).like(pattern),
                    func.lower(Course.description).like(pattern),
                )
            )
        if category:
            conditions.append(Course.category == category)
        if difficulty:
            conditions.append(Course.difficulty == difficulty)

        base_query = select(Course, User.name).join(User, Course.created_by == User.id)
        for condition in conditions:
            base_query = base_query.where(condition)

        count_query = select(func.count()).select_from(Course)
        for condition in conditions:
            count_query = count_query.where(condition)

        total_count = (await self._session.execute(count_query)).scalar_one()
        rows = (
            await self._session.execute(
                base_query.order_by(Course.created_at).offset(offset).limit(limit)
            )
        ).all()
        return [(row[0], row[1]) for row in rows], total_count
