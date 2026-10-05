"""Data access for the progress_snapshots table. Depends on repository/db.py,
repository/models.py, types/. Append-only: exposes append() only, never update()/delete() —
specs/design/data-models.md §13.
"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import Enrollment, ProgressSnapshot


class ProgressSnapshotRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def append(
        self,
        *,
        enrollment_id: uuid.UUID,
        progress_percentage: int,
        completed_lessons: int,
        total_lessons: int,
    ) -> ProgressSnapshot:
        """One new row per snapshot event (enrollment creation or lesson completion), never an
        UPDATE of an existing row (specs/design/data-models.md §9)."""
        snapshot = ProgressSnapshot(
            enrollment_id=enrollment_id,
            progress_percentage=progress_percentage,
            completed_lessons=completed_lessons,
            total_lessons=total_lessons,
        )
        self._session.add(snapshot)
        await self._session.flush()
        return snapshot

    async def get_latest_by_enrollment(self, enrollment_id: uuid.UUID) -> ProgressSnapshot | None:
        """Current progress = latest snapshot row — O(1) read via the
        (enrollment_id, snapshot_at DESC) index, never calculated on demand."""
        result = await self._session.execute(
            select(ProgressSnapshot)
            .where(ProgressSnapshot.enrollment_id == enrollment_id)
            .order_by(ProgressSnapshot.snapshot_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def list_latest_percentages(self, *, course_id: uuid.UUID | None = None) -> list[int]:
        """The latest `progress_percentage` per enrollment, optionally scoped to one course —
        the pre-computed aggregation source for instructor/admin analytics band counts (E5-S2
        AC1, AC4). A single query (vs. a per-enrollment N+1 loop) to meet the <3s NFR for the
        MVP dataset (100-500 learners, E5-S2 AC5)."""
        latest_at_subquery = (
            select(
                ProgressSnapshot.enrollment_id,
                func.max(ProgressSnapshot.snapshot_at).label("latest_at"),
            )
            .group_by(ProgressSnapshot.enrollment_id)
            .subquery()
        )
        query = select(ProgressSnapshot.progress_percentage).join(
            latest_at_subquery,
            (ProgressSnapshot.enrollment_id == latest_at_subquery.c.enrollment_id)
            & (ProgressSnapshot.snapshot_at == latest_at_subquery.c.latest_at),
        )
        if course_id is not None:
            query = query.join(Enrollment, ProgressSnapshot.enrollment_id == Enrollment.id).where(
                Enrollment.course_id == course_id
            )

        result = await self._session.execute(query)
        return [row[0] for row in result.all()]
