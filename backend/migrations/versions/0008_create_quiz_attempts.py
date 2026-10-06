"""create quiz_attempts table + append-only trigger

Revision ID: 0008
Revises: 0007
Create Date: 2026-10-05

Forward-only (NFR-05): downgrade() is intentionally a no-op.

A DB trigger backs the append-only guarantee independently of the repository layer only
exposing append() (specs/design/data-models.md §13), mirroring the pattern established for
audit_logs in migrations/versions/0002_create_audit_logs.py. `answers_fingerprint` is an
addition beyond §8's documented columns — see src/repository/models.py's QuizAttempt docstring.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("quiz_id", sa.Uuid(), sa.ForeignKey("quizzes.id"), nullable=False),
        sa.Column("learner_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("answers", sa.JSON(), nullable=False),
        sa.Column("answers_fingerprint", sa.String(64), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "quiz_id",
            "learner_id",
            "answers_fingerprint",
            name="uq_quiz_attempts_quiz_id_learner_id_answers_fingerprint",
        ),
    )
    op.create_index("ix_quiz_attempts_quiz_id", "quiz_attempts", ["quiz_id"])
    op.create_index("ix_quiz_attempts_learner_id", "quiz_attempts", ["learner_id"])
    op.create_index(
        "ix_quiz_attempts_quiz_id_learner_id_score",
        "quiz_attempts",
        ["quiz_id", "learner_id", "score"],
    )
    op.execute(
        """
        CREATE TRIGGER quiz_attempts_no_update
        BEFORE UPDATE ON quiz_attempts
        BEGIN
            SELECT RAISE(ABORT, 'quiz_attempts is append-only: UPDATE not allowed');
        END;
        """
    )
    op.execute(
        """
        CREATE TRIGGER quiz_attempts_no_delete
        BEFORE DELETE ON quiz_attempts
        BEGIN
            SELECT RAISE(ABORT, 'quiz_attempts is append-only: DELETE not allowed');
        END;
        """
    )


def downgrade() -> None:
    pass
