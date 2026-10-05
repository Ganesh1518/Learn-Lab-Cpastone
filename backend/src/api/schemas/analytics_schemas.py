"""Pydantic response DTOs for instructor and admin analytics endpoints (E5-S2)."""

from pydantic import BaseModel


class CourseAnalyticsResponse(BaseModel):
    learner_count_by_band: dict[str, int]


class AdminAnalyticsResponse(BaseModel):
    total_enrollments: int
    total_courses: int
    total_learners: int
    total_instructors: int


class AdminEngagementResponse(BaseModel):
    average_progress_percentage: int
    learner_count_by_band: dict[str, int]
