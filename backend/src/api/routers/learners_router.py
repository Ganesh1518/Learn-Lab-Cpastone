"""GET /learners/{id}/progress — the learner cross-course progress view (E1-S3 AC1 RBAC
example; api-contracts.md "Learner Cross-Course View", gap-filled from E5-S1/E3-S2 repository
and service logic rather than duplicating it).
"""

import uuid

from fastapi import APIRouter

from src.api.deps import CurrentUser, DbSession
from src.api.schemas.enrollment_schemas import (
    LearnerCourseProgressItem,
    LearnerCourseProgressListResponse,
)
from src.service.authorization_service import AuthorizationService
from src.service.progress_service import build_progress_service

router = APIRouter()


@router.get("/{learner_id}/progress", response_model=LearnerCourseProgressListResponse)
async def get_learner_progress(
    learner_id: uuid.UUID, db: DbSession, actor: CurrentUser
) -> LearnerCourseProgressListResponse:
    AuthorizationService.require_self_or_admin(actor, learner_id)

    rows = await build_progress_service(db).list_learner_progress(learner_id)
    return LearnerCourseProgressListResponse(
        items=[
            LearnerCourseProgressItem(
                course_id=row.course_id,
                course_title=row.course_title,
                enrollment_id=row.enrollment_id,
                progress_percentage=row.progress_percentage,
                progress_band=row.progress_band,
            )
            for row in rows
        ]
    )
