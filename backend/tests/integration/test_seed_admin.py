"""Integration tests for scripts/seed_admin.py against a real (tempfile) SQLite database —
exercises the actual UserRepository/AuthService path, not fakes, since this script's whole job
is a real pre-flight check against the live database.
"""

from pathlib import Path

import pytest

from scripts.seed_admin import DatabaseNotEmptyError, seed_admin
from src.repository.db import Base, create_engine_and_session_factory
from src.types.enums import Role


@pytest.fixture
async def empty_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_path = tmp_path / "seed_admin_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_path}")

    engine, _ = create_engine_and_session_factory(f"sqlite+aiosqlite:///{db_path}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()


async def test_seed_admin_creates_first_admin_on_empty_database(empty_db: None) -> None:
    user_id = await seed_admin(
        email="admin@example.com", password="correct-horse-battery", name="Admin"
    )

    assert user_id is not None


async def test_seed_admin_persists_admin_role(empty_db: None) -> None:
    from src.config.settings import get_settings
    from src.repository.user_repository import UserRepository

    await seed_admin(email="admin@example.com", password="correct-horse-battery", name="Admin")

    engine, session_factory = create_engine_and_session_factory(get_settings().database_url)
    try:
        async with session_factory() as session:
            user = await UserRepository(session).get_by_email("admin@example.com")
            assert user is not None
            assert user.role == Role.ADMIN
    finally:
        await engine.dispose()


async def test_seed_admin_refuses_when_a_user_already_exists(empty_db: None) -> None:
    await seed_admin(email="first@example.com", password="correct-horse-battery", name="First")

    with pytest.raises(DatabaseNotEmptyError):
        await seed_admin(
            email="second@example.com", password="correct-horse-battery", name="Second"
        )


async def test_seed_admin_does_not_create_second_user_after_refusal(empty_db: None) -> None:
    from src.config.settings import get_settings
    from src.repository.user_repository import UserRepository

    await seed_admin(email="first@example.com", password="correct-horse-battery", name="First")
    with pytest.raises(DatabaseNotEmptyError):
        await seed_admin(
            email="second@example.com", password="correct-horse-battery", name="Second"
        )

    engine, session_factory = create_engine_and_session_factory(get_settings().database_url)
    try:
        async with session_factory() as session:
            assert await UserRepository(session).get_by_email("second@example.com") is None
    finally:
        await engine.dispose()
