"""Reproduces and guards against the rate-limiter TOCTOU race: concurrent login requests for
the same (email, IP) must not be able to collectively exceed 5 failed attempts within the
window by racing between the limit check and the credential lookup.
"""

import asyncio
import uuid
from datetime import UTC, datetime

import pytest

from src.repository.models import User
from src.service.auth_service import AuthService
from src.types.enums import Role
from src.types.errors import InvalidCredentialsException, RateLimitedException

JWT_SECRET = "concurrency-test-secret-at-least-32-bytes-long"
TEST_IP = "203.0.113.50"


class _YieldingUserRepository:
    """Like FakeUserRepository, but get_by_email genuinely yields to the event loop (mirroring
    a real DB call's I/O wait) so concurrent tasks actually interleave instead of running to
    completion back-to-back within a single scheduler tick."""

    def __init__(self) -> None:
        self._users_by_email: dict[str, User] = {}

    async def create(self, *, email: str, password_hash: str, name: str, role: Role) -> User:
        user = User(
            id=uuid.uuid4(),
            email=email,
            password_hash=password_hash,
            name=name,
            role=role,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        self._users_by_email[email] = user
        return user

    async def get_by_email(self, email: str) -> User | None:
        await asyncio.sleep(0)
        return self._users_by_email.get(email)

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return next((u for u in self._users_by_email.values() if u.id == user_id), None)


@pytest.fixture
def auth_service() -> AuthService:
    return AuthService(_YieldingUserRepository())  # type: ignore[arg-type]


async def test_concurrent_login_attempts_cannot_bypass_the_rate_limit(
    auth_service: AuthService,
) -> None:
    await auth_service.register(
        email="concurrent.attacker@example.com",
        password="correct-horse-battery",
        name="Concurrent Attacker",
    )

    async def attempt() -> str:
        try:
            await auth_service.login(
                email="concurrent.attacker@example.com",
                password="wrong-password",
                jwt_secret=JWT_SECRET,
                jwt_expires_in=86400,
                ip_address=TEST_IP,
            )
            return "unexpected_success"
        except InvalidCredentialsException:
            return "invalid_credentials"
        except RateLimitedException:
            return "rate_limited"

    results = await asyncio.gather(*(attempt() for _ in range(10)))

    invalid_credentials_count = results.count("invalid_credentials")
    rate_limited_count = results.count("rate_limited")

    assert invalid_credentials_count <= 5, (
        f"expected at most 5 attempts to reach credential verification, got "
        f"{invalid_credentials_count} — the rate limit was bypassed by concurrency"
    )
    assert rate_limited_count == 10 - invalid_credentials_count
    assert "unexpected_success" not in results
