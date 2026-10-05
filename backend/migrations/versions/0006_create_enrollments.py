"""create enrollments table + append-only trigger

Revision ID: 0006
Revises: 0005
Create Date: 2026-10-05

Forward-only (NFR-05): downgrade() is intentionally a no-op.

A DB trigger backs the append-only guarantee independently of the repository layer only
exposing append() (specs/design/data-models.md §13), mirroring the pattern established for
audit_logs in migrations/versions/0002_create_audit_logs.py.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "enrollments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("learner_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("course_id", sa.Uuid(), sa.ForeignKey("courses.id"), nullable=False),
        sa.Column("enrolled_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_enrollments_learner_id", "enrollments", ["learner_id"])
    op.create_index("ix_enrollments_course_id", "enrollments", ["course_id"])
    op.create_unique_constraint(
        "uq_enrollments_learner_id_course_id", "enrollments", ["learner_id", "course_id"]
    )

    op.execute(
        """
        CREATE TRIGGER enrollments_no_update
        BEFORE UPDATE ON enrollments
        BEGIN
            SELECT RAISE(ABORT, 'enrollments is append-only: UPDATE not allowed');
        END;
        """
    )
    op.execute(
        """
        CREATE TRIGGER enrollments_no_delete
        BEFORE DELETE ON enrollments
        BEGIN
            SELECT RAISE(ABORT, 'enrollments is append-only: DELETE not allowed');
        END;
        """
    )


def downgrade() -> None:
    pass
