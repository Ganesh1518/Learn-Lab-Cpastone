"""Unit tests for login rate limiting (E1-S2 Notes, api-contracts.md): max 5 failed attempts
per (email, IP) within a 15-minute sliding window, then 429 RATE_LIMITED.
"""

import pytest

from src.service.auth_service import AuthService
from src.types.errors import InvalidCredentialsException, RateLimitedException
from tests.unit.test_auth_service import JWT_SECRET, TEST_IP, FakeUserRepository


@pytest.fixture
def auth_service() -> AuthService:
    return AuthService(FakeUserRepository())  # type: ignore[arg-type]


async def test_sixth_failed_attempt_within_window_is_rate_limited(
    auth_service: AuthService,
) -> None:
    """5 failed attempts per (email, IP) within the window are allowed; the 6th raises
    RateLimitedException (429) instead of INVALID_CREDENTIALS."""
    await auth_service.register(
        email="rate.limited@example.com", password="correct-horse-battery", name="Rate Limited"
    )

    for _ in range(5):
        with pytest.raises(InvalidCredentialsException):
            await auth_service.login(
                email="rate.limited@example.com",
                password="wrong-password",
                jwt_secret=JWT_SECRET,
                jwt_expires_in=86400,
                ip_address=TEST_IP,
            )

    with pytest.raises(RateLimitedException) as exc_info:
        await auth_service.login(
            email="rate.limited@example.com",
            password="wrong-password",
            jwt_secret=JWT_SECRET,
            jwt_expires_in=86400,
            ip_address=TEST_IP,
        )
    assert exc_info.value.code == "RATE_LIMITED"


async def test_rate_limit_blocks_even_a_correct_password_once_tripped(
    auth_service: AuthService,
) -> None:
    """Once the window is exhausted, even the correct password is rejected — the limiter must
    trip before credential verification runs."""
    await auth_service.register(
        email="rate.limited.correct@example.com",
        password="correct-horse-battery",
        name="Rate Limited",
    )
    for _ in range(5):
        with pytest.raises(InvalidCredentialsException):
            await auth_service.login(
                email="rate.limited.correct@example.com",
                password="wrong-password",
                jwt_secret=JWT_SECRET,
                jwt_expires_in=86400,
                ip_address=TEST_IP,
            )

    with pytest.raises(RateLimitedException):
        await auth_service.login(
            email="rate.limited.correct@example.com",
            password="correct-horse-battery",
            jwt_secret=JWT_SECRET,
            jwt_expires_in=86400,
            ip_address=TEST_IP,
        )


async def test_rate_limit_is_keyed_per_email_and_ip_pair(auth_service: AuthService) -> None:
    """A different IP address for the same email gets its own independent attempt count."""
    await auth_service.register(
        email="shared.email@example.com", password="correct-horse-battery", name="Shared"
    )

    for _ in range(5):
        with pytest.raises(InvalidCredentialsException):
            await auth_service.login(
                email="shared.email@example.com",
                password="wrong-password",
                jwt_secret=JWT_SECRET,
                jwt_expires_in=86400,
                ip_address="198.51.100.20",
            )

    # A different IP for the same email is a different rate-limit key — not yet tripped.
    token = await auth_service.login(
        email="shared.email@example.com",
        password="correct-horse-battery",
        jwt_secret=JWT_SECRET,
        jwt_expires_in=86400,
        ip_address="198.51.100.21",
    )
    assert token.access_token


async def test_successful_login_resets_the_failed_attempt_counter(
    auth_service: AuthService,
) -> None:
    """A successful login clears prior failed attempts so a later burst of failures gets the
    full 5-attempt allowance again, rather than inheriting a partially-used counter."""
    await auth_service.register(
        email="resets.counter@example.com", password="correct-horse-battery", name="Resets"
    )

    for _ in range(4):
        with pytest.raises(InvalidCredentialsException):
            await auth_service.login(
                email="resets.counter@example.com",
                password="wrong-password",
                jwt_secret=JWT_SECRET,
                jwt_expires_in=86400,
                ip_address="198.51.100.30",
            )

    await auth_service.login(
        email="resets.counter@example.com",
        password="correct-horse-battery",
        jwt_secret=JWT_SECRET,
        jwt_expires_in=86400,
        ip_address="198.51.100.30",
    )

    # Counter was reset by the success above, so another 4 failures still should not trip it.
    for _ in range(4):
        with pytest.raises(InvalidCredentialsException):
            await auth_service.login(
                email="resets.counter@example.com",
                password="wrong-password",
                jwt_secret=JWT_SECRET,
                jwt_expires_in=86400,
                ip_address="198.51.100.30",
            )


async def test_stale_rate_limit_keys_are_removed_after_pruning() -> None:
    """A key with zero attempts left inside the window must be dropped from the limiter's
    dict entirely, not kept as an empty list — otherwise a key that fails once and never
    retries grows the dict forever (a memory-exhaustion vector via many distinct fake
    emails)."""
    from datetime import UTC, datetime, timedelta

    from src.service.auth_service import _LoginRateLimiter

    limiter = _LoginRateLimiter(max_attempts=5, window=timedelta(minutes=15))
    key = ("stale.key@example.com", "203.0.113.99")

    # Seed one long-expired attempt directly, bypassing check_and_reserve's own pruning.
    limiter._failed_attempts[key] = [datetime.now(UTC) - timedelta(minutes=16)]
    assert key in limiter._failed_attempts

    limiter._prune(key)

    assert key not in limiter._failed_attempts
