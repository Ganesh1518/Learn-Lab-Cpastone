"""Pydantic request/response DTOs for quiz and question endpoints."""

from uuid import UUID

from pydantic import BaseModel

from src.types.enums import QuestionType


class CreateQuizRequest(BaseModel):
    title: str | None = None


class QuizResponse(BaseModel):
    quiz_id: UUID
    lesson_id: UUID
    title: str
    question_count: int


class CreateQuestionRequest(BaseModel):
    """`type` is a raw string (not QuestionType) so an invalid value reaches the service layer
    as INVALID_QUESTION_TYPE (400) instead of Pydantic's own 422 — mirrors the Optional-field
    pattern in auth_schemas.py."""

    type: str | None = None
    text: str | None = None
    options: list[str] | None = None
    correct_answer: str | bool | None = None
    order: int | None = None


class QuestionResponse(BaseModel):
    question_id: UUID
    quiz_id: UUID
    type: QuestionType
    text: str
    order: int


class QuestionListItem(BaseModel):
    question_id: UUID
    type: QuestionType
    text: str
    options: list[str] | None
    order: int


class QuestionListResponse(BaseModel):
    items: list[QuestionListItem]
