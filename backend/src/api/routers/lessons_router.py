"""POST/GET /courses/{course_id}/modules/{module_id}/lessons (E2-S2 AC2, AC4, AC5, AC6)."""

import uuid

from fastapi import APIRouter

from src.api.deps import CurrentUser, DbSession, OptionalUser
from src.api.schemas.course_schemas import CreateLessonRequest, LessonListResponse, LessonResponse
from src.service.course_service import build_course_service

router = APIRouter()


def _to_lesson_response(lesson: object) -> LessonResponse:
    """`lesson` is a src.repository.models.Lesson row; typed as `object` here because api/ may
    not import repository/ directly (NFR-08, tests/architecture/test_layers.py)."""
    return LessonResponse(
        lesson_id=lesson.id,  # type: ignore[attr-defined]
        module_id=lesson.module_id,  # type: ignore[attr-defined]
        title=lesson.title,  # type: ignore[attr-defined]
        content=lesson.content,  # type: ignore[attr-defined]
        order=lesson.order,  # type: ignore[attr-defined]
    )


@router.post(
    "/{course_id}/modules/{module_id}/lessons", response_model=LessonResponse, status_code=201
)
async def add_lesson(
    course_id: uuid.UUID,
    module_id: uuid.UUID,
    body: CreateLessonRequest,
    db: DbSession,
    actor: CurrentUser,
) -> LessonResponse:
    lesson = await build_course_service(db).add_lesson(
        actor=actor,
        course_id=course_id,
        module_id=module_id,
        title=body.title,
        content=body.content,
        order=body.order,
    )
    return _to_lesson_response(lesson)


@router.get("/{course_id}/modules/{module_id}/lessons", response_model=LessonListResponse)
async def list_lessons(
    course_id: uuid.UUID, module_id: uuid.UUID, db: DbSession, actor: OptionalUser
) -> LessonListResponse:
    lessons = await build_course_service(db).list_lessons(
        actor=actor, course_id=course_id, module_id=module_id
    )
    return LessonListResponse(items=[_to_lesson_response(lesson) for lesson in lessons])
