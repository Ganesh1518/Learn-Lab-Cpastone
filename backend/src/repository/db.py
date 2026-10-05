"""SQLAlchemy async engine/session factory. Depends on types/, config/ only.

Lifespan-managed: src/api/main.py creates the engine and session factory once at startup and
disposes the engine at shutdown (see .claude/skills/code-gen/SKILL.md "Database Session
Lifecycle").
"""

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models (src/repository/models.py)."""


def create_engine_and_session_factory(
    database_url: str,
) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(database_url, future=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    return engine, session_factory
