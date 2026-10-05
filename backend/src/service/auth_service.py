"""Registration, login, and JWT issuance/verification (E1-S1, E1-S2).

Depends on repository/, types/, config/.
"""

import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import User
from src.repository.user_repository import UserRepository
from src.service.authorization_service import AuthenticatedActor
from src.types.enums import Role
from src.types.errors import (
    DuplicateEmailException,
    InvalidCredentialsException,
    InvalidEmailFormatException,
    MissingFieldException,
    PasswordTooShortException,
    RateLimitedException,
    UnauthenticatedException,
    UserNotFoundException,
)

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_MIN_PASSWORD_LENGTH = 8
_JWT_ALGORITHM = "HS256"
_LOGIN_RATE_LIMIT_MAX_ATTEMPTS = 5
_LOGIN_RATE_LIMIT_WINDOW = timedelta(minutes=15)


class _LoginRateLimiter:
    """In-memory sliding window keyed on (email, IP) — E1-S2 Notes / api-contracts.md: 5
    failed attempts / 15 min. A single process-wide instance is intentional: rate-limit state
    must survive across requests, so it cannot live on a per-request service instance.

    check_and_reserve() must be called synchronously, before any `await`, in login(). asyncio
    tasks only interleave at `await` points — a synchronous method body runs to completion
    without being preempted — so performing the check-and-increment as one synchronous call
    closes the TOCTOU window that existed between a separate check() and a later
    record_failure() (which ran only after awaiting the credential lookup, letting concurrent
    requests all pass the check before any of them recorded a failure).

    Known accepted limitation (reviewed, not a defect to fix): reservations are optimistic —
    every call reserves a slot before the outcome is known, and clear() wipes the whole
    (email, IP) bucket on any success, not just the caller's own reservation. Under concurrent
    requests for the same (email, IP), a successful login can erase a sibling request's
    still-in-flight failed-attempt record, and a burst of 6+ truly simultaneous correct-password
    requests could see the trailing ones rejected before an earlier one resolves and clears.
    This affects only the limiter's precision under same-account concurrent traffic — it does
    not weaken authentication or let an attacker guess more passwords than the 5/15min budget
    allows, since laundering a failure this way requires a concurrent *success* on the same
    credentials, which an attacker without the password cannot produce. Acceptable for the
    current single-process MVP; revisit only if real-world concurrent-login patterns make this
    user-visible.
    """

    def __init__(self, max_attempts: int, window: timedelta) -> None:
        self._max_attempts = max_attempts
        self._window = window
        self._failed_attempts: dict[tuple[str, str], list[datetime]] = {}

    def check_and_reserve(self, email: str, ip_address: str) -> None:
        key = (email, ip_address)
        attempts = self._prune(key)
        if len(attempts) >= self._max_attempts:
            raise RateLimitedException()
        self._failed_attempts[key] = [*attempts, datetime.now(UTC)]

    def clear(self, email: str, ip_address: str) -> None:
        self._failed_attempts.pop((email, ip_address), None)

    def _prune(self, key: tuple[str, str]) -> list[datetime]:
        cutoff = datetime.now(UTC) - self._window
        attempts = [t for t in self._failed_attempts.get(key, []) if t > cutoff]
        if attempts:
            self._failed_attempts[key] = attempts
        else:
            # Drop the key entirely rather than storing an empty list — otherwise a key that
            # fails once and never retries stays in the dict forever (unbounded growth / a
            # memory-exhaustion vector via many distinct fake emails).
            self._failed_attempts.pop(key, None)
        return attempts


_login_rate_limiter = _LoginRateLimiter(
    max_attempts=_LOGIN_RATE_LIMIT_MAX_ATTEMPTS, window=_LOGIN_RATE_LIMIT_WINDOW
)


@dataclass(frozen=True)
class TokenResult:
    access_token: str
    expires_in: int


@dataclass(frozen=True)
class RoleUpdateResult:
    user: User
    old_role: Role


class AuthService:
    def __init__(self, user_repository: UserRepository) -> None:
        self._user_repository = user_repository

    async def register(
        self,
        *,
        email: str | None,
        password: str | None,
        name: str | None,
        role: Role = Role.LEARNER,
    ) -> User:
        if not email:
            raise MissingFieldException("email")
        if not password:
            raise MissingFieldException("password")
        if not name:
            raise MissingFieldException("name")
        if not _EMAIL_PATTERN.match(email):
            raise InvalidEmailFormatException()
        if len(password) < _MIN_PASSWORD_LENGTH:
            raise PasswordTooShortException()
        if await self._user_repository.get_by_email(email) is not None:
            raise DuplicateEmailException()

        password_hash = _hash_password(password)
        return await self._user_repository.create(
            email=email, password_hash=password_hash, name=name, role=role
        )

    async def login(
        self,
        *,
        email: str | None,
        password: str | None,
        jwt_secret: str,
        jwt_expires_in: int,
        ip_address: str,
    ) -> TokenResult:
        if not email:
            raise MissingFieldException("email")
        if not password:
            raise MissingFieldException("password")

        _login_rate_limiter.check_and_reserve(email, ip_address)

        user = await self._user_repository.get_by_email(email)
        if user is None or not _verify_password(password, user.password_hash):
            raise InvalidCredentialsException()

        _login_rate_limiter.clear(email, ip_address)
        access_token = _issue_token(
            user_id=user.id,
            email=user.email,
            role=user.role,
            jwt_secret=jwt_secret,
            jwt_expires_in=jwt_expires_in,
        )
        return TokenResult(access_token=access_token, expires_in=jwt_expires_in)

    async def update_role(self, user_id: uuid.UUID, role: Role) -> RoleUpdateResult | None:
        """Backs PATCH /admin/users/{id}/role (E1-S3 AC6). Returns the prior role alongside the
        updated user so the caller can write a role-changed audit entry with old/new state."""
        user = await self._user_repository.get_by_id(user_id)
        if user is None:
            return None

        old_role = user.role
        updated_user = await self._user_repository.update_role(user_id, role)
        if updated_user is None:
            # The user existed moments ago (get_by_id above) but is gone now — an invariant
            # violation, not an expected "not found" input. `assert` would be stripped under
            # -O/PYTHONOPTIMIZE; raise explicitly so this fails loudly and deterministically.
            raise UserNotFoundException()
        return RoleUpdateResult(user=updated_user, old_role=old_role)

    @staticmethod
    def verify_token(token: str, jwt_secret: str) -> AuthenticatedActor:
        try:
            payload = jwt.decode(token, jwt_secret, algorithms=[_JWT_ALGORITHM])
            return AuthenticatedActor(
                user_id=uuid.UUID(payload["user_id"]),
                email=payload["email"],
                role=Role(payload["role"]),
            )
        except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
            raise UnauthenticatedException() from exc


def build_auth_service(session: AsyncSession) -> AuthService:
    """Factory used by the API layer so routers depend on service/, never repository/
    directly (specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere")."""
    return AuthService(UserRepository(session))


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def _issue_token(
    *, user_id: object, email: str, role: Role, jwt_secret: str, jwt_expires_in: int
) -> str:
    now = datetime.now(UTC)
    payload = {
        "user_id": str(user_id),
        "email": email,
        "role": role.value,
        "exp": now + timedelta(seconds=jwt_expires_in),
        "iat": now,
    }
    return jwt.encode(payload, jwt_secret, algorithm=_JWT_ALGORITHM)
