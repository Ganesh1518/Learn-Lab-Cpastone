"""Shared domain enums used across all layers.

Every member here is a field type defined in specs/design/data-models.md. This file has zero
dependencies on any other layer per .claude/skills/architecture/SKILL.md.
"""

from enum import StrEnum


class Role(StrEnum):
    """User.role — specs/design/data-models.md §1."""

    LEARNER = "learner"
    INSTRUCTOR = "instructor"
    ADMIN = "admin"


class CourseState(StrEnum):
    """Course.state — specs/design/data-models.md §2."""

    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    UNPUBLISHED = "UNPUBLISHED"
    ARCHIVED = "ARCHIVED"


class Difficulty(StrEnum):
    """Course.difficulty — specs/design/data-models.md §2."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class QuestionType(StrEnum):
    """Question.type — specs/design/data-models.md §6."""

    MCQ = "MCQ"
    TRUE_FALSE = "TRUE_FALSE"


class ProgressBand(StrEnum):
    """Derived progress_band boundaries — specs/design/data-models.md §9."""

    BAND_0_25 = "0-25"
    BAND_25_50 = "25-50"
    BAND_50_75 = "50-75"
    BAND_75_100 = "75-100"


class AuditEntityType(StrEnum):
    """AuditLog.entity_type — specs/design/data-models.md §11."""

    USER = "user"
    COURSE = "course"
    ENROLLMENT = "enrollment"
    QUIZ_ATTEMPT = "quiz_attempt"
    LESSON_COMPLETION = "lesson_completion"
