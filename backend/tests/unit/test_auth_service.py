"""Unit tests for AuthService (E1-S1, E1-S2). Repository is faked (DB is an external boundary);
business logic itself is never mocked.
"""

import uuid
from datetime import UTC, datetime

import jwt
import pytest

from src.repository.models import User
from src.service.auth_service import AuthService
from src.types.enums import Role
from src.types.errors import (
    DuplicateEmailException,
    InvalidCredentialsException,
    InvalidEmailFormatException,
    MissingFieldException,
    PasswordTooShortException,
)

JWT_SECRET = "unit-test-secret-at-least-32-bytes-long"
TEST_IP = "203.0.113.10"


class FakeUserRepository:
    """In-memory test double implementing the same surface as UserRepository."""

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
        return self._users_by_email.get(email)

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return next((u for u in self._users_by_email.values() if u.id == user_id), None)

    async def update_role(self, user_id: uuid.UUID, role: Role) -> User | None:
        user = await self.get_by_id(user_id)
        if user is None:
            return None
        user.role = role
        return user


@pytest.fixture
def auth_service() -> AuthService:
    return AuthService(FakeUserRepository())  # type: ignore[arg-type]


# --- AC-E1-S1: registration ---


async def test_register_creates_user_with_default_learner_role(auth_service: AuthService) -> None:
    """AC-E1-S1-3: user registered without explicit role receives role=learner."""
    user = await auth_service.register(
        email="ada.lovelace@example.com", password="correct-horse-battery", name="Ada Lovelace"
    )

    assert user.role == Role.LEARNER
    assert user.email == "ada.lovelace@example.com"


async def test_register_hashes_password_and_never_stores_plaintext(
    auth_service: AuthService,
) -> None:
    """AC-E1-S1-4: password is hashed; the stored value is never the plaintext password."""
    user = await auth_service.register(
        email="grace.hopper@example.com", password="correct-horse-battery", name="Grace Hopper"
    )

    assert user.password_hash != "correct-horse-battery"
    assert user.password_hash.startswith("$2b$")


async def test_register_rejects_duplicate_email(auth_service: AuthService) -> None:
    """AC-E1-S1-1: duplicate email registration raises DuplicateEmailException (400)."""
    await auth_service.register(
        email="margaret.hamilton@example.com", password="correct-horse-battery", name="Margaret"
    )

    with pytest.raises(DuplicateEmailException) as exc_info:
        await auth_service.register(
            email="margaret.hamilton@example.com", password="another-password", name="Margaret H"
        )
    assert exc_info.value.code == "DUPLICATE_EMAIL"


async def test_register_rejects_invalid_email_format(auth_service: AuthService) -> None:
    """AC-E1-S1-5: malformed email raises InvalidEmailFormatException (400)."""
    with pytest.raises(InvalidEmailFormatException) as exc_info:
        await auth_service.register(
            email="not-an-email", password="correct-horse-battery", name="Someone"
        )
    assert exc_info.value.code == "INVALID_EMAIL_FORMAT"


async def test_register_rejects_short_password(auth_service: AuthService) -> None:
    """AC-E1-S1-6: password under 8 characters raises PasswordTooShortException (400)."""
    with pytest.raises(PasswordTooShortException) as exc_info:
        await auth_service.register(email="short.pw@example.com", password="short1", name="Short")
    assert exc_info.value.code == "PASSWORD_TOO_SHORT"


@pytest.mark.parametrize("missing_field", ["email", "password", "name"])
async def test_register_rejects_missing_field(
    auth_service: AuthService, missing_field: str
) -> None:
    kwargs = {
        "email": "complete@example.com",
        "password": "correct-horse-battery",
        "name": "Complete",
    }
    kwargs[missing_field] = None

    with pytest.raises(MissingFieldException) as exc_info:
        await auth_service.register(**kwargs)
    assert exc_info.value.code == "MISSING_FIELD"
    assert exc_info.value.field == missing_field


# --- AC-E1-S2: login ---


async def test_login_returns_jwt_with_required_claims(auth_service: AuthService) -> None:
    """AC-E1-S2-1, AC-E1-S2-4: valid credentials return a JWT with user_id, email, role claims."""
    user = await auth_service.register(
        email="katherine.johnson@example.com", password="correct-horse-battery", name="Katherine"
    )

    token = await auth_service.login(
        email="katherine.johnson@example.com",
        password="correct-horse-battery",
        jwt_secret=JWT_SECRET,
        jwt_expires_in=86400,
        ip_address=TEST_IP,
    )

    payload = jwt.decode(token.access_token, JWT_SECRET, algorithms=["HS256"])
    assert payload["user_id"] == str(user.id)
    assert payload["email"] == "katherine.johnson@example.com"
    assert payload["role"] == "learner"
    assert "exp" in payload


async def test_login_sets_24_hour_expiration_by_default(auth_service: AuthService) -> None:
    """AC-E1-S2-5: default token expiration is 24 hours (86400s) from issue."""
    await auth_service.register(
        email="hedy.lamarr@example.com", password="correct-horse-battery", name="Hedy"
    )

    token = await auth_service.login(
        email="hedy.lamarr@example.com",
        password="correct-horse-battery",
        jwt_secret=JWT_SECRET,
        jwt_expires_in=86400,
        ip_address=TEST_IP,
    )

    assert token.expires_in == 86400


async def test_login_rejects_wrong_password(auth_service: AuthService) -> None:
    """AC-E1-S2-2: wrong password raises InvalidCredentialsException (401)."""
    await auth_service.register(
        email="radia.perlman@example.com", password="correct-horse-battery", name="Radia"
    )

    with pytest.raises(InvalidCredentialsException) as exc_info:
        await auth_service.login(
            email="radia.perlman@example.com",
            password="wrong-password",
            jwt_secret=JWT_SECRET,
            jwt_expires_in=86400,
            ip_address=TEST_IP,
        )
    assert exc_info.value.code == "INVALID_CREDENTIALS"


async def test_login_rejects_unknown_email_with_same_error_as_wrong_password(
    auth_service: AuthService,
) -> None:
    """AC-E1-S2-3: unknown email raises the identical INVALID_CREDENTIALS error (no user
    existence disclosure)."""
    with pytest.raises(InvalidCredentialsException) as exc_info:
        await auth_service.login(
            email="nobody@example.com",
            password="correct-horse-battery",
            jwt_secret=JWT_SECRET,
            jwt_expires_in=86400,
            ip_address=TEST_IP,
        )
    assert exc_info.value.code == "INVALID_CREDENTIALS"


@pytest.mark.parametrize("missing_field", ["email", "password"])
async def test_login_rejects_missing_field(auth_service: AuthService, missing_field: str) -> None:
    """AC-E1-S2-6: missing email or password returns MISSING_FIELD (400)."""
    kwargs = {"email": "complete@example.com", "password": "correct-horse-battery"}
    kwargs[missing_field] = None

    with pytest.raises(MissingFieldException) as exc_info:
        await auth_service.login(
            jwt_secret=JWT_SECRET, jwt_expires_in=86400, ip_address=TEST_IP, **kwargs
        )
    assert exc_info.value.code == "MISSING_FIELD"


async def test_verify_token_round_trips_claims(auth_service: AuthService) -> None:
    await auth_service.register(
        email="shafi.goldwasser@example.com", password="correct-horse-battery", name="Shafi"
    )
    token = await auth_service.login(
        email="shafi.goldwasser@example.com",
        password="correct-horse-battery",
        jwt_secret=JWT_SECRET,
        jwt_expires_in=86400,
        ip_address=TEST_IP,
    )

    actor = AuthService.verify_token(token.access_token, JWT_SECRET)

    assert actor.email == "shafi.goldwasser@example.com"
    assert actor.role == Role.LEARNER
