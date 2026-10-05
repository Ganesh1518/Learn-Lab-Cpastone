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


class TitleTooShortException(DomainError):
    code = "TITLE_TOO_SHORT"
    status_code = 400

    def __init__(self, minimum_length: int) -> None:
        super().__init__(f"Title must be at least {minimum_length} characters")


class CourseNotFoundException(DomainError):
    code = "COURSE_NOT_FOUND"
    status_code = 404

    def __init__(self) -> None:
        super().__init__("Course not found")


class ModuleNotFoundException(DomainError):
    code = "MODULE_NOT_FOUND"
    status_code = 404

    def __init__(self) -> None:
        super().__init__("Module not found")


class LessonNotFoundException(DomainError):
    code = "LESSON_NOT_FOUND"
    status_code = 404

    def __init__(self) -> None:
        super().__init__("Lesson not found")


class QuizNotFoundException(DomainError):
    code = "QUIZ_NOT_FOUND"
    status_code = 404

    def __init__(self) -> None:
        super().__init__("Quiz not found")


class CourseNotEditableException(DomainError):
    code = "COURSE_NOT_EDITABLE"
    status_code = 409

    def __init__(self) -> None:
        super().__init__("Course is not editable in its current state")


class InvalidCourseStateTransitionException(DomainError):
    code = "INVALID_COURSE_STATE_TRANSITION"
    status_code = 409

    def __init__(self) -> None:
        super().__init__("Requested course state transition is not valid")


class CourseNotPublishableException(DomainError):
    code = "COURSE_NOT_PUBLISHABLE"
    status_code = 409

    def __init__(self) -> None:
        super().__init__("Course must have at least one module with one lesson to be published")


class InvalidQuestionTypeException(DomainError):
    code = "INVALID_QUESTION_TYPE"
    status_code = 400

    def __init__(self) -> None:
        super().__init__("Question type must be MCQ or TRUE_FALSE")


class InvalidQueryParamException(DomainError):
    code = "INVALID_QUERY_PARAM"
    status_code = 400

    def __init__(self, param: str) -> None:
        super().__init__(f"Invalid value for query parameter: {param}")
        self.param = param


class DuplicateEnrollmentException(DomainError):
    code = "DUPLICATE_ENROLLMENT"
    status_code = 409

    def __init__(self) -> None:
        super().__init__("Learner is already enrolled in this course")


class EnrollmentNotAllowedException(DomainError):
    code = "ENROLLMENT_NOT_ALLOWED"
    status_code = 409

    def __init__(self) -> None:
        super().__init__("Course is not open for enrollment")


class EnrollmentNotFoundException(DomainError):
    code = "ENROLLMENT_NOT_FOUND"
    status_code = 404

    def __init__(self) -> None:
        super().__init__("Enrollment not found")


class NotEnrolledException(DomainError):
    code = "NOT_ENROLLED"
    status_code = 403

    def __init__(self) -> None:
        super().__init__("Learner has no enrollment in this quiz's course")


class QuizNotReadyException(DomainError):
    code = "QUIZ_NOT_READY"
    status_code = 409

    def __init__(self) -> None:
        super().__init__("Quiz has no questions yet")


class AttemptNotFoundException(DomainError):
    code = "ATTEMPT_NOT_FOUND"
    status_code = 404

    def __init__(self) -> None:
        super().__init__("Quiz attempt not found")
