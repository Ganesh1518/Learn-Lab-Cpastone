"""create lesson_completions and progress_snapshots tables + append-only triggers

Revision ID: 0007
Revises: 0006
Create Date: 2026-10-05

Forward-only (NFR-05): downgrade() is intentionally a no-op.

DB triggers back the append-only guarantee independently of the repository layer only exposing
append() (specs/design/data-models.md §13), mirroring the pattern established for audit_logs in
migrations/versions/0002_create_audit_logs.py.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "lesson_completions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("learner_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("lesson_id", sa.Uuid(), sa.ForeignKey("lessons.id"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_lesson_completions_learner_id", "lesson_completions", ["learner_id"])
    op.create_unique_constraint(
        "uq_lesson_completions_learner_id_lesson_id",
        "lesson_completions",
        ["learner_id", "lesson_id"],
    )
    op.execute(
        """
        CREATE TRIGGER lesson_completions_no_update
        BEFORE UPDATE ON lesson_completions
        BEGIN
            SELECT RAISE(ABORT, 'lesson_completions is append-only: UPDATE not allowed');
        END;
        """
    )
    op.execute(
        """
        CREATE TRIGGER lesson_completions_no_delete
        BEFORE DELETE ON lesson_completions
        BEGIN
            SELECT RAISE(ABORT, 'lesson_completions is append-only: DELETE not allowed');
        END;
        """
    )

    op.create_table(
        "progress_snapshots",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("enrollment_id", sa.Uuid(), sa.ForeignKey("enrollments.id"), nullable=False),
        sa.Column("progress_percentage", sa.Integer(), nullable=False),
        sa.Column("completed_lessons", sa.Integer(), nullable=False),
        sa.Column("total_lessons", sa.Integer(), nullable=False),
        sa.Column("snapshot_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_progress_snapshots_enrollment_id_snapshot_at",
        "progress_snapshots",
        ["enrollment_id", "snapshot_at"],
    )
    op.execute(
        """
        CREATE TRIGGER progress_snapshots_no_update
        BEFORE UPDATE ON progress_snapshots
        BEGIN
            SELECT RAISE(ABORT, 'progress_snapshots is append-only: UPDATE not allowed');
        END;
        """
    )
    op.execute(
        """
        CREATE TRIGGER progress_snapshots_no_delete
        BEFORE DELETE ON progress_snapshots
        BEGIN
            SELECT RAISE(ABORT, 'progress_snapshots is append-only: DELETE not allowed');
        END;
        """
    )


def downgrade() -> None:
    pass
