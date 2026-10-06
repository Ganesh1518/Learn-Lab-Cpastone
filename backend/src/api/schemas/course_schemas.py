"""Pydantic request/response DTOs for course, module, and lesson endpoints.

Fields that back a MISSING_FIELD error are Optional so FastAPI validation doesn't short-circuit
with its own 422 before the service layer can raise the AC-mandated 400 (see auth_schemas.py).
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from src.types.enums import CourseState, Difficulty


class CreateCourseRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    category: str | None = None
    difficulty: Difficulty = Difficulty.BEGINNER


class CourseResponse(BaseModel):
    course_id: UUID
    title: str
    description: str
    category: str
    difficulty: Difficulty
    state: CourseState
    created_by: UUID
    created_at: datetime
    updated_at: datetime


class CreateModuleRequest(BaseModel):
    title: str | None = None
    order: int | None = None


class ModuleResponse(BaseModel):
    module_id: UUID
    course_id: UUID
    title: str
    order: int


class ModuleListResponse(BaseModel):
    items: list[ModuleResponse]


class CreateLessonRequest(BaseModel):
    title: str | None = None
    content: str | None = None
    order: int | None = None


class LessonResponse(BaseModel):
    lesson_id: UUID
    module_id: UUID
    title: str
    content: str
    order: int


class LessonListResponse(BaseModel):
    items: list[LessonResponse]


class CourseStateUpdateRequest(BaseModel):
    state: CourseState


class CourseStateUpdateResponse(BaseModel):
    course_id: UUID
    state: CourseState
    updated_at: datetime


class CourseCatalogItem(BaseModel):
    course_id: UUID
    title: str
    description: str
    category: str
    difficulty: Difficulty
    instructor_name: str
    enrollment_button_enabled: bool = True


class CourseCatalogResponse(BaseModel):
    items: list[CourseCatalogItem]
    page: int
    limit: int
    total_count: int


class InstructorCourseListResponse(BaseModel):
    items: list[CourseResponse]
