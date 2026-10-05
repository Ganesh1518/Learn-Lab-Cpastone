"""POST /enrollments, GET /courses/{id}/learners, GET /enrollments/{id}/progress,
POST /enrollments/{id}/lessons/{id}/complete (E3-S2, E5-S1)."""

import uuid

from fastapi import APIRouter, Response

from src.api.deps import CorrelationId, CurrentUser, DbSession
from src.api.schemas.enrollment_schemas import (
    CourseLearnersResponse,
    CreateEnrollmentRequest,
    EnrollmentResponse,
    LearnerProgressItem,
    LessonCompletionResponse,
    ProgressResponse,
)
from src.service.audit_service import build_audit_service
from src.service.enrollment_service import build_enrollment_service
from src.service.progress_service import build_progress_service

router = APIRouter()


@router.post("/enrollments", response_model=EnrollmentResponse, status_code=201)
async def create_enrollment(
    body: CreateEnrollmentRequest,
    db: DbSession,
    actor: CurrentUser,
    correlation_id: CorrelationId,
) -> EnrollmentResponse:
    enrollment = await build_enrollment_service(db).enroll(actor=actor, course_id=body.course_id)

    await build_audit_service(db).log_enrollment_created(
        enrollment_id=enrollment.id,
        learner_id=enrollment.learner_id,
        course_id=enrollment.course_id,
        correlation_id=correlation_id,
    )

    return EnrollmentResponse(
        enrollment_id=enrollment.id,
        learner_id=enrollment.learner_id,
        course_id=enrollment.course_id,
        enrolled_at=enrollment.enrolled_at,
    )


@router.get("/courses/{course_id}/learners", response_model=CourseLearnersResponse)
async def list_course_learners(
    course_id: uuid.UUID, db: DbSession, actor: CurrentUser
) -> CourseLearnersResponse:
    rows = await build_enrollment_service(db).list_learners_for_course(
        actor=actor, course_id=course_id
    )
    return CourseLearnersResponse(
        items=[
            LearnerProgressItem(
                learner_id=row.learner.id,
                email=row.learner.email,
                name=row.learner.name,
                current_progress_percentage=row.current_progress_percentage,
                progress_band=row.progress_band,
                enrollment_date=row.enrollment.enrolled_at,
            )
            for row in rows
        ]
    )


@router.get("/enrollments/{enrollment_id}/progress", response_model=ProgressResponse)
async def get_progress(
    enrollment_id: uuid.UUID, db: DbSession, actor: CurrentUser
) -> ProgressResponse:
    result = await build_progress_service(db).get_progress(actor=actor, enrollment_id=enrollment_id)
    return ProgressResponse(
        enrollment_id=result.snapshot.enrollment_id,
        progress_percentage=result.snapshot.progress_percentage,
        progress_band=result.progress_band,
        completed_lessons=result.snapshot.completed_lessons,
        total_lessons=result.snapshot.total_lessons,
    )


@router.post(
    "/enrollments/{enrollment_id}/lessons/{lesson_id}/complete",
    response_model=LessonCompletionResponse,
)
async def complete_lesson(
    enrollment_id: uuid.UUID,
    lesson_id: uuid.UUID,
    db: DbSession,
    actor: CurrentUser,
    correlation_id: CorrelationId,
    response: Response,
) -> LessonCompletionResponse:
    """201 on first completion, 200 on the idempotent repeat (E5-S1 AC2)."""
    result = await build_progress_service(db).complete_lesson(
        actor=actor, enrollment_id=enrollment_id, lesson_id=lesson_id
    )

    if result.created:
        await build_audit_service(db).log_lesson_completed(
            completion_id=result.completion.id,
            learner_id=result.completion.learner_id,
            lesson_id=result.completion.lesson_id,
            correlation_id=correlation_id,
        )
    response.status_code = 201 if result.created else 200

    return LessonCompletionResponse(
        completion_id=result.completion.id,
        learner_id=result.completion.learner_id,
        lesson_id=result.completion.lesson_id,
        completed_at=result.completion.completed_at,
    )
