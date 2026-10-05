"""Data access for the modules table. Depends on repository/db.py, repository/models.py, types/."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import Module


class ModuleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, *, course_id: uuid.UUID, title: str, order: int) -> Module:
        module = Module(course_id=course_id, title=title, order=order)
        self._session.add(module)
        await self._session.flush()
        return module

    async def get_by_id(self, module_id: uuid.UUID) -> Module | None:
        return await self._session.get(Module, module_id)

    async def list_by_course(self, course_id: uuid.UUID) -> list[Module]:
        result = await self._session.execute(
            select(Module).where(Module.course_id == course_id).order_by(Module.order)
        )
        return list(result.scalars().all())
