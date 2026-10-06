"""Pydantic request/response DTOs for enrollment, learner-list, and progress endpoints."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from src.types.enums import ProgressBand


class CreateEnrollmentRequest(BaseModel):
    course_id: UUID | None = None


class EnrollmentResponse(BaseModel):
    enrollment_id: UUID
    learner_id: UUID
    course_id: UUID
    enrolled_at: datetime


class LearnerProgressItem(BaseModel):
    learner_id: UUID
    email: str
    name: str
    current_progress_percentage: int
    progress_band: ProgressBand
    enrollment_date: datetime


class CourseLearnersResponse(BaseModel):
    items: list[LearnerProgressItem]


class ProgressResponse(BaseModel):
    enrollment_id: UUID
    progress_percentage: int
    progress_band: ProgressBand
    completed_lessons: int
    total_lessons: int


class LessonCompletionResponse(BaseModel):
    completion_id: UUID
    learner_id: UUID
    lesson_id: UUID
    completed_at: datetime


class LearnerCourseProgressItem(BaseModel):
    course_id: UUID
    course_title: str
    enrollment_id: UUID
    progress_percentage: int
    progress_band: ProgressBand


class LearnerCourseProgressListResponse(BaseModel):
    items: list[LearnerCourseProgressItem]
