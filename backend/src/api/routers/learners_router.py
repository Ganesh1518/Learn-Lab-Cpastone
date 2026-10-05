"""GET /learners/{id}/progress (E1-S3 AC1 — the RBAC violation example endpoint).

Progress tracking (E5-S1) is not implemented until a later sprint group, so an authorized caller
receives the api-contracts.md response shape with an empty list rather than fabricated data. The
RBAC check itself — the only behavior E1-S3 requires of this route — is fully enforced.
"""

import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from src.api.deps import CurrentUser
from src.service.authorization_service import AuthorizationService

router = APIRouter()


class LearnerProgressResponse(BaseModel):
    items: list[dict[str, object]] = []


@router.get("/{learner_id}/progress", response_model=LearnerProgressResponse)
async def get_learner_progress(
    learner_id: uuid.UUID, actor: CurrentUser
) -> LearnerProgressResponse:
    AuthorizationService.require_self_or_admin(actor, learner_id)
    return LearnerProgressResponse(items=[])
