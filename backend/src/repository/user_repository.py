"""Data access for the users table. Depends on repository/db.py, repository/models.py, types/."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import User
from src.types.enums import Role


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, *, email: str, password_hash: str, name: str, role: Role) -> User:
        user = User(email=email, password_hash=password_hash, name=name, role=role)
        self._session.add(user)
        await self._session.flush()
        return user

    async def get_by_email(self, email: str) -> User | None:
        result = await self._session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self._session.get(User, user_id)

    async def update_role(self, user_id: uuid.UUID, role: Role) -> User | None:
        user = await self.get_by_id(user_id)
        if user is None:
            return None
        user.role = role
        await self._session.flush()
        return user

    async def count_by_role(self, role: Role) -> int:
        """Backs GET /api/admin/analytics `total_learners`/`total_instructors` (E5-S2 AC3)."""
        result = await self._session.execute(
            select(func.count()).select_from(User).where(User.role == role)
        )
        return result.scalar_one()
