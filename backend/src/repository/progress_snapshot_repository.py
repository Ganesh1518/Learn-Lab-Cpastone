"""Data access for the progress_snapshots table. Depends on repository/db.py,
repository/models.py, types/. Append-only: exposes append() only, never update()/delete() —
specs/design/data-models.md §13.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.models import ProgressSnapshot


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
