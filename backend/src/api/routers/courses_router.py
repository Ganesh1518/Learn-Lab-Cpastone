"""POST /courses, GET /courses, GET /courses/{id}, PATCH /courses/{id}/state
(E2-S1, E2-S3, E3-S1)."""

import uuid

from fastapi import APIRouter, Query

from src.api.deps import CorrelationId, CurrentUser, DbSession, OptionalUser
from src.api.schemas.analytics_schemas import CourseAnalyticsResponse
from src.api.schemas.course_schemas import (
    CourseCatalogItem,
    CourseCatalogResponse,
    CourseResponse,
    CourseStateUpdateRequest,
    CourseStateUpdateResponse,
    CreateCourseRequest,
    InstructorCourseListResponse,
)
from src.service.analytics_service import build_analytics_service
from src.service.audit_service import build_audit_service
from src.service.catalog_service import build_catalog_service
from src.service.course_service import build_course_service
from src.service.course_state_service import build_course_state_service
from src.types.enums import Difficulty
from src.types.errors import InvalidQueryParamException

router = APIRouter()


def _to_course_response(course: object) -> CourseResponse:
    """`course` is a src.repository.models.Course row; typed as `object` here because api/ may
    not import repository/ directly (NFR-08, tests/architecture/test_layers.py)."""
    return CourseResponse(
        course_id=course.id,  # type: ignore[attr-defined]
        title=course.title,  # type: ignore[attr-defined]
        description=course.description,  # type: ignore[attr-defined]
        category=course.category,  # type: ignore[attr-defined]
        difficulty=course.difficulty,  # type: ignore[attr-defined]
        state=course.state,  # type: ignore[attr-defined]
        created_by=course.created_by,  # type: ignore[attr-defined]
        created_at=course.created_at,  # type: ignore[attr-defined]
        updated_at=course.updated_at,  # type: ignore[attr-defined]
    )


@router.post("", response_model=CourseResponse, status_code=201)
async def create_course(
    body: CreateCourseRequest, db: DbSession, actor: CurrentUser
) -> CourseResponse:
    course = await build_course_service(db).create_course(
        actor=actor,
        title=body.title,
        description=body.description,
        category=body.category,
        difficulty=body.difficulty,
    )
    return _to_course_response(course)


@router.get("", response_model=CourseCatalogResponse)
async def browse_courses(
    db: DbSession,
    search: str | None = None,
    category: str | None = None,
    difficulty: str | None = None,
    page: int = Query(default=1),
    limit: int = Query(default=10),
) -> CourseCatalogResponse:
    parsed_difficulty = None
    if difficulty is not None:
        try:
            parsed_difficulty = Difficulty(difficulty)
        except ValueError as exc:
            raise InvalidQueryParamException("difficulty") from exc

    result = await build_catalog_service(db).browse(
        search=search, category=category, difficulty=parsed_difficulty, page=page, limit=limit
    )
    return CourseCatalogResponse(
        items=[
            CourseCatalogItem(
                course_id=item.course.id,
                title=item.course.title,
                description=item.course.description,
                category=item.course.category,
                difficulty=item.course.difficulty,
                instructor_name=item.instructor_name,
            )
            for item in result.items
        ],
        page=result.page,
        limit=result.limit,
        total_count=result.total_count,
    )


@router.get("/mine", response_model=InstructorCourseListResponse)
async def list_own_courses(db: DbSession, actor: CurrentUser) -> InstructorCourseListResponse:
    """GET /api/courses/mine — an instructor's own courses across every state. Design-completion
    gap-fill: api-contracts.md specifies no such endpoint, only the admin-scoped
    GET /api/admin/courses. Registered before `/{course_id}` so "mine" is never matched as a
    course_id path param."""
    courses = await build_course_service(db).list_own_courses(actor=actor)
    return InstructorCourseListResponse(items=[_to_course_response(course) for course in courses])


@router.get("/{course_id}", response_model=CourseResponse)
async def get_course(course_id: uuid.UUID, db: DbSession, actor: OptionalUser) -> CourseResponse:
    course = await build_course_service(db).get_course_for_actor(actor=actor, course_id=course_id)
    return _to_course_response(course)


@router.patch("/{course_id}/state", response_model=CourseStateUpdateResponse)
async def update_course_state(
    course_id: uuid.UUID,
    body: CourseStateUpdateRequest,
    db: DbSession,
    actor: CurrentUser,
    correlation_id: CorrelationId,
) -> CourseStateUpdateResponse:
    result = await build_course_state_service(db).transition(
        actor=actor, course_id=course_id, target_state=body.state
    )

    await build_audit_service(db).log_course_state_changed(
        course_id=result.course.id,
        actor_id=actor.user_id,
        old_state=result.old_state.value,
        new_state=result.course.state.value,
        action=result.action,
        correlation_id=correlation_id,
    )

    return CourseStateUpdateResponse(
        course_id=result.course.id,
        state=result.course.state,
        updated_at=result.course.updated_at,
    )


@router.get("/{course_id}/analytics", response_model=CourseAnalyticsResponse)
async def get_course_analytics(
    course_id: uuid.UUID, db: DbSession, actor: CurrentUser
) -> CourseAnalyticsResponse:
    learner_count_by_band = await build_analytics_service(db).get_course_analytics(
        actor=actor, course_id=course_id
    )
    return CourseAnalyticsResponse(learner_count_by_band=learner_count_by_band)
