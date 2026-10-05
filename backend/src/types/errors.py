"""Typed domain exceptions.

Each exception carries a machine-readable `code` and an HTTP `status_code` so a single
exception handler (src/api/main.py) can map any DomainError to the error envelope defined in
specs/design/api-contracts.md without per-route try/except blocks.
"""


class DomainError(Exception):
    """Base class for all domain exceptions. Never raised directly."""

    code: str = "DOMAIN_ERROR"
    status_code: int = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class MissingFieldException(DomainError):
    code = "MISSING_FIELD"
    status_code = 400

    def __init__(self, field: str) -> None:
        super().__init__(f"Missing required field: {field}")
        self.field = field


class InvalidEmailFormatException(DomainError):
    code = "INVALID_EMAIL_FORMAT"
    status_code = 400

    def __init__(self) -> None:
        super().__init__("Invalid email format")


class PasswordTooShortException(DomainError):
    code = "PASSWORD_TOO_SHORT"
    status_code = 400

    def __init__(self) -> None:
        super().__init__("Password must be at least 8 characters")


class DuplicateEmailException(DomainError):
    code = "DUPLICATE_EMAIL"
    status_code = 400

    def __init__(self) -> None:
        super().__init__("Email is already registered")


class InvalidCredentialsException(DomainError):
    code = "INVALID_CREDENTIALS"
    status_code = 401

    def __init__(self) -> None:
        super().__init__("Invalid email or password")


class RateLimitedException(DomainError):
    code = "RATE_LIMITED"
    status_code = 429

    def __init__(self) -> None:
        super().__init__("Too many failed login attempts. Try again later.")


class UnauthenticatedException(DomainError):
    code = "UNAUTHENTICATED"
    status_code = 401

    def __init__(self, message: str = "Missing or invalid bearer token") -> None:
        super().__init__(message)


class ForbiddenResourceAccessException(DomainError):
    code = "FORBIDDEN_RESOURCE_ACCESS"
    status_code = 403

    def __init__(self, message: str = "You do not have access to this resource") -> None:
        super().__init__(message)


class AdminRoleRequiredException(DomainError):
    code = "ADMIN_ROLE_REQUIRED"
    status_code = 403

    def __init__(self) -> None:
        super().__init__("Admin role required for this action")


class UserNotFoundException(DomainError):
    code = "USER_NOT_FOUND"
    status_code = 404

    def __init__(self) -> None:
        super().__init__("User not found")


class PiiInAuditDetailsException(DomainError):
    code = "PII_IN_AUDIT_DETAILS"
    status_code = 400

    def __init__(self, field: str) -> None:
        super().__init__(f"Audit log details must not contain PII field: {field}")
        self.field = field
