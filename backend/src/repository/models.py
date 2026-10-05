"""ORM table definitions — one class per entity in specs/design/data-models.md.

Group A owns User and AuditLog. Group B adds Course, Module, Lesson, Quiz, Question. Group C
adds Enrollment, LessonCompletion, and ProgressSnapshot. Later groups append QuizAttempt.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from src.repository.db import Base
from src.types.enums import AuditEntityType, CourseState, Difficulty, QuestionType, Role


def _utcnow() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[Role] = mapped_column(
        SAEnum(Role, native_enum=False, length=20), nullable=False, default=Role.LEARNER
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class AuditLog(Base):
    """Append-only. Populated exclusively via AuditLogRepository.append(); no application code
    path issues UPDATE/DELETE (backed by a DB trigger — see migrations/versions/0002_*)."""

    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_entity_type_entity_id", "entity_type", "entity_id"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    correlation_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    entity_type: Mapped[AuditEntityType] = mapped_column(
        SAEnum(AuditEntityType, native_enum=False, length=30), nullable=False
    )
    entity_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    old_state: Mapped[str | None] = mapped_column(String(50), nullable=True)
    new_state: Mapped[str | None] = mapped_column(String(50), nullable=True)
    details: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class Course(Base):
    """Group B — specs/design/data-models.md §2. State machine lives in
    src/service/course_state_service.py, not here (transition validity depends on the current
    row value and must emit an audit log entry atomically)."""

    __tablename__ = "courses"
    __table_args__ = (
        Index("ix_courses_state", "state"),
        Index("ix_courses_category_difficulty", "category", "difficulty"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    difficulty: Mapped[Difficulty] = mapped_column(
        SAEnum(Difficulty, native_enum=False, length=20),
        nullable=False,
        default=Difficulty.BEGINNER,
    )
    state: Mapped[CourseState] = mapped_column(
        SAEnum(CourseState, native_enum=False, length=20),
        nullable=False,
        default=CourseState.DRAFT,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class Module(Base):
    """specs/design/data-models.md §3."""

    __tablename__ = "modules"
    __table_args__ = (UniqueConstraint("course_id", "order", name="uq_modules_course_id_order"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    course_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("courses.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class Lesson(Base):
    """specs/design/data-models.md §4."""

    __tablename__ = "lessons"
    __table_args__ = (UniqueConstraint("module_id", "order", name="uq_lessons_module_id_order"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    module_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("modules.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(String, nullable=False)
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class Quiz(Base):
    """specs/design/data-models.md §5. question_count is derived (COUNT(*) over questions), not
    a stored column — avoids a second mutable counter that could drift from the real count."""

    __tablename__ = "quizzes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    lesson_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("lessons.id"), nullable=False, unique=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class Question(Base):
    """specs/design/data-models.md §6. correct_answer is never serialized in any API response
    until the owning learner has submitted an attempt — enforced in the service layer's
    response serialization, not the schema."""

    __tablename__ = "questions"
    __table_args__ = (UniqueConstraint("quiz_id", "order", name="uq_questions_quiz_id_order"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    quiz_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("quizzes.id"), nullable=False, index=True)
    type: Mapped[QuestionType] = mapped_column(
        SAEnum(QuestionType, native_enum=False, length=20), nullable=False
    )
    text: Mapped[str] = mapped_column(String, nullable=False)
    options: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    correct_answer: Mapped[str] = mapped_column(String(10), nullable=False)
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class Enrollment(Base):
    """specs/design/data-models.md §7. Append-only — populated exclusively via
    EnrollmentRepository.append(). UNIQUE(learner_id, course_id) is the DB-level guarantee
    behind the duplicate-enrollment race (E3-S2 AC2/AC6)."""

    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("learner_id", "course_id", name="uq_enrollments_learner_id_course_id"),
        Index("ix_enrollments_course_id", "course_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    learner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    course_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("courses.id"), nullable=False)
    enrolled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class LessonCompletion(Base):
    """specs/design/data-models.md §10. Append-only — populated exclusively via
    LessonCompletionRepository.append(). UNIQUE(learner_id, lesson_id) backs idempotent
    completion marking (E5-S1 AC2/AC6)."""

    __tablename__ = "lesson_completions"
    __table_args__ = (
        UniqueConstraint(
            "learner_id", "lesson_id", name="uq_lesson_completions_learner_id_lesson_id"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    learner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    lesson_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("lessons.id"), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class QuizAttempt(Base):
    """specs/design/data-models.md §8. Append-only — populated exclusively via
    QuizAttemptRepository.append(). `answers_fingerprint` is an addition beyond §8's documented
    columns: a sha256 hex digest of the canonicalized `answers` payload, used as the idempotency
    key for UNIQUE(quiz_id, learner_id, answers_fingerprint) — the same "constraint is the source
    of truth, not a prior check-then-insert read" pattern as LessonCompletion, but scoped to
    content rather than just (learner_id, lesson_id) so a learner's later attempt with genuinely
    different answers still creates a new row (E4-S2 Notes: "multiple attempts per learner
    allowed and encouraged")."""

    __tablename__ = "quiz_attempts"
    __table_args__ = (
        UniqueConstraint(
            "quiz_id",
            "learner_id",
            "answers_fingerprint",
            name="uq_quiz_attempts_quiz_id_learner_id_answers_fingerprint",
        ),
        Index("ix_quiz_attempts_quiz_id_learner_id_score", "quiz_id", "learner_id", "score"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    quiz_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("quizzes.id"), nullable=False, index=True)
    learner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    answers: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    answers_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


class ProgressSnapshot(Base):
    """specs/design/data-models.md §9. Append-only — one new row per lesson completion event,
    never an UPDATE of an existing row. The latest row per enrollment_id is the current
    progress; progress_band is a derived read-time function of progress_percentage, not stored
    (see src/service/progress_service.py)."""

    __tablename__ = "progress_snapshots"
    __table_args__ = (
        Index("ix_progress_snapshots_enrollment_id_snapshot_at", "enrollment_id", "snapshot_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    enrollment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("enrollments.id"), nullable=False)
    progress_percentage: Mapped[int] = mapped_column(Integer, nullable=False)
    completed_lessons: Mapped[int] = mapped_column(Integer, nullable=False)
    total_lessons: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
