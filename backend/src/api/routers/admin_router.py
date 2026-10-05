"""POST /admin/users, PATCH /admin/users/{id}/role (E1-S3 AC6).

Defense in depth: the `AdminUser` dependency checks the API-layer boundary, and the handler
calls AuthorizationService.require_admin again — an independent service-layer re-check (E1-S3
AC5), so a future call site that reuses this router's logic without the dependency still fails
closed.
"""

import uuid

from fastapi import APIRouter

from src.api.deps import AdminUser, CorrelationId, DbSession
from src.api.schemas.analytics_schemas import AdminAnalyticsResponse, AdminEngagementResponse
from src.api.schemas.auth_schemas import (
    CreateUserAsAdminRequest,
    RegisterResponse,
    RoleUpdateRequest,
    RoleUpdateResponse,
)
from src.service.analytics_service import build_analytics_service
from src.service.audit_service import build_audit_service
from src.service.auth_service import build_auth_service
from src.service.authorization_service import AuthorizationService
from src.types.errors import UserNotFoundException

router = APIRouter()


@router.post("/users", response_model=RegisterResponse, status_code=201)
async def create_user(
    body: CreateUserAsAdminRequest, db: DbSession, actor: AdminUser
) -> RegisterResponse:
    AuthorizationService.require_admin(actor)
    auth_service = build_auth_service(db)
    user = await auth_service.register(
        email=body.email, password=body.password, name=body.name, role=body.role
    )
    return RegisterResponse(
        user_id=user.id,
        email=user.email,
        name=user.name,
        role=user.role,
        created_at=user.created_at,
    )


@router.patch("/users/{user_id}/role", response_model=RoleUpdateResponse)
async def update_user_role(
    user_id: uuid.UUID,
    body: RoleUpdateRequest,
    db: DbSession,
    actor: AdminUser,
    correlation_id: CorrelationId,
) -> RoleUpdateResponse:
    AuthorizationService.require_admin(actor)
    auth_service = build_auth_service(db)
    result = await auth_service.update_role(user_id, body.role)
    if result is None:
        raise UserNotFoundException()

    await build_audit_service(db).log_role_changed(
        actor_id=actor.user_id,
        target_user_id=result.user.id,
        old_role=result.old_role,
        new_role=result.user.role,
        correlation_id=correlation_id,
    )

    return RoleUpdateResponse(user_id=result.user.id, role=result.user.role)


@router.get("/analytics", response_model=AdminAnalyticsResponse)
async def get_admin_analytics(db: DbSession, actor: AdminUser) -> AdminAnalyticsResponse:
    result = await build_analytics_service(db).get_admin_analytics(actor=actor)
    return AdminAnalyticsResponse(
        total_enrollments=result.total_enrollments,
        total_courses=result.total_courses,
        total_learners=result.total_learners,
        total_instructors=result.total_instructors,
    )


@router.get("/analytics/engagement", response_model=AdminEngagementResponse)
async def get_admin_engagement(db: DbSession, actor: AdminUser) -> AdminEngagementResponse:
    result = await build_analytics_service(db).get_admin_engagement(actor=actor)
    return AdminEngagementResponse(
        average_progress_percentage=result.average_progress_percentage,
        learner_count_by_band=result.learner_count_by_band,
    )
