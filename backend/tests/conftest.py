"""Shared pytest fixtures. Sets required env vars BEFORE importing the app so tests never depend
on a developer's local .env file (`.claude/skills/code-gen/SKILL.md` — "Isolate tests from .env
files").
"""

import os

os.environ.setdefault("JWT_SECRET", "test-secret-for-ci-do-not-use-in-prod")
os.environ.setdefault("JWT_EXPIRES_IN", "86400")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("ALLOWED_ORIGINS", "http://localhost:3000")

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from src.api.deps import get_db
from src.api.main import create_app
from src.repository.db import Base


@pytest_asyncio.fixture
async def test_engine() -> AsyncEngine:
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def session_factory(test_engine: AsyncEngine):
    return async_sessionmaker(test_engine, expire_on_commit=False)


@pytest_asyncio.fixture
async def app(session_factory):
    application = create_app(
        session_factory=session_factory, allowed_origins=["http://localhost:3000"]
    )

    async def _get_db():
        async with session_factory() as session:
            yield session
            await session.commit()

    application.dependency_overrides[get_db] = _get_db
    yield application


@pytest_asyncio.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
