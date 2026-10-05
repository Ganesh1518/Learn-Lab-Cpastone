"""Pydantic request/response DTOs for quiz, question, and quiz-attempt endpoints."""

from datetime import datetime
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


class SubmitAttemptRequest(BaseModel):
    """`answers` is `object | None` (not `dict[str, str | bool] | None`) so a malformed payload
    (e.g. a list) reaches the service layer as MISSING_FIELD (400) instead of Pydantic's own
    422 — mirrors CreateQuestionRequest's Optional-field pattern."""

    answers: object | None = None


class AttemptResponse(BaseModel):
    """`correct_answers` is deliberately a partial map, not the full answer key: it only
    contains an entry for a question the learner answered incorrectly (populated by
    quiz_attempt_service._wrong_answer_corrections()). Unanswered and correctly-answered
    questions are never included — see that function's docstring for why."""

    attempt_id: UUID
    quiz_id: UUID
    learner_id: UUID
    score: int
    submitted_at: datetime
    correct_answers: dict[str, str]


class AttemptListItem(BaseModel):
    attempt_id: UUID
    score: int
    submitted_at: datetime


class AttemptListResponse(BaseModel):
    items: list[AttemptListItem]
