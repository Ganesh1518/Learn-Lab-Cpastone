"""POST .../quiz, GET /quizzes/{id}, GET /lessons/{id}/quiz, POST /quizzes/{id}/questions,
GET /quizzes/{id}/questions (E4-S1); POST/GET /quizzes/{id}/attempts,
GET /quizzes/{id}/attempts/{attempt_id} (E4-S2)."""

import uuid

from fastapi import APIRouter, Query

from src.api.deps import CorrelationId, CurrentUser, DbSession, OptionalUser
from src.api.schemas.quiz_schemas import (
    AttemptListItem,
    AttemptListResponse,
    AttemptResponse,
    CreateQuestionRequest,
    CreateQuizRequest,
    QuestionListItem,
    QuestionListResponse,
    QuestionResponse,
    QuizResponse,
    SubmitAttemptRequest,
)
from src.service.audit_service import build_audit_service
from src.service.quiz_attempt_service import build_quiz_attempt_service
from src.service.quiz_service import build_quiz_service

router = APIRouter()


def _to_quiz_response(quiz: object, question_count: int) -> QuizResponse:
    """`quiz` is a src.repository.models.Quiz row; typed as `object` here because api/ may not
    import repository/ directly (NFR-08, tests/architecture/test_layers.py)."""
    return QuizResponse(
        quiz_id=quiz.id,  # type: ignore[attr-defined]
        lesson_id=quiz.lesson_id,  # type: ignore[attr-defined]
        title=quiz.title,  # type: ignore[attr-defined]
        question_count=question_count,
    )


@router.post(
    "/courses/{course_id}/lessons/{lesson_id}/quiz", response_model=QuizResponse, status_code=201
)
async def create_quiz(
    course_id: uuid.UUID,
    lesson_id: uuid.UUID,
    body: CreateQuizRequest,
    db: DbSession,
    actor: CurrentUser,
) -> QuizResponse:
    quiz = await build_quiz_service(db).create_quiz(
        actor=actor, course_id=course_id, lesson_id=lesson_id, title=body.title
    )
    return _to_quiz_response(quiz, question_count=0)


@router.get("/quizzes/{quiz_id}", response_model=QuizResponse)
async def get_quiz(quiz_id: uuid.UUID, db: DbSession, actor: OptionalUser) -> QuizResponse:
    quiz, question_count = await build_quiz_service(db).get_quiz(actor=actor, quiz_id=quiz_id)
    return _to_quiz_response(quiz, question_count=question_count)


@router.get("/lessons/{lesson_id}/quiz", response_model=QuizResponse)
async def get_quiz_by_lesson(
    lesson_id: uuid.UUID, db: DbSession, actor: OptionalUser
) -> QuizResponse:
    quiz, question_count = await build_quiz_service(db).get_quiz_by_lesson(
        actor=actor, lesson_id=lesson_id
    )
    return _to_quiz_response(quiz, question_count=question_count)


@router.post("/quizzes/{quiz_id}/questions", response_model=QuestionResponse, status_code=201)
async def add_question(
    quiz_id: uuid.UUID, body: CreateQuestionRequest, db: DbSession, actor: CurrentUser
) -> QuestionResponse:
    question = await build_quiz_service(db).add_question(
        actor=actor,
        quiz_id=quiz_id,
        type_=body.type,
        text=body.text,
        options=body.options,
        correct_answer=body.correct_answer,
        order=body.order,
    )
    return QuestionResponse(
        question_id=question.id,
        quiz_id=question.quiz_id,
        type=question.type,
        text=question.text,
        order=question.order,
    )


@router.get("/quizzes/{quiz_id}/questions", response_model=QuestionListResponse)
async def list_questions(
    quiz_id: uuid.UUID, db: DbSession, actor: CurrentUser
) -> QuestionListResponse:
    questions = await build_quiz_service(db).list_questions(actor=actor, quiz_id=quiz_id)
    return QuestionListResponse(
        items=[
            QuestionListItem(
                question_id=question.id,
                type=question.type,
                text=question.text,
                options=question.options,
                order=question.order,
            )
            for question in questions
        ]
    )


@router.post("/quizzes/{quiz_id}/attempts", response_model=AttemptResponse, status_code=201)
async def submit_attempt(
    quiz_id: uuid.UUID,
    body: SubmitAttemptRequest,
    db: DbSession,
    actor: CurrentUser,
    correlation_id: CorrelationId,
) -> AttemptResponse:
    result = await build_quiz_attempt_service(db).submit_attempt(
        actor=actor, quiz_id=quiz_id, answers=body.answers
    )

    if result.created:
        await build_audit_service(db).log_quiz_attempt_submitted(
            attempt_id=result.attempt.id,
            learner_id=result.attempt.learner_id,
            quiz_id=quiz_id,
            score=result.attempt.score,
            correlation_id=correlation_id,
        )

    return AttemptResponse(
        attempt_id=result.attempt.id,
        quiz_id=result.attempt.quiz_id,
        learner_id=result.attempt.learner_id,
        score=result.attempt.score,
        submitted_at=result.attempt.submitted_at,
        correct_answers=result.correct_answers,
    )


@router.get("/quizzes/{quiz_id}/attempts", response_model=AttemptListResponse)
async def list_attempts(
    quiz_id: uuid.UUID,
    db: DbSession,
    actor: CurrentUser,
    learner_id: uuid.UUID | None = None,
    best: bool = Query(default=False),
) -> AttemptListResponse:
    attempts = await build_quiz_attempt_service(db).list_attempts(
        actor=actor, quiz_id=quiz_id, learner_id=learner_id, best=best
    )
    return AttemptListResponse(
        items=[
            AttemptListItem(
                attempt_id=attempt.id, score=attempt.score, submitted_at=attempt.submitted_at
            )
            for attempt in attempts
        ]
    )


@router.get("/quizzes/{quiz_id}/attempts/{attempt_id}", response_model=AttemptResponse)
async def get_attempt(
    quiz_id: uuid.UUID, attempt_id: uuid.UUID, db: DbSession, actor: CurrentUser
) -> AttemptResponse:
    attempt, correct_answers = await build_quiz_attempt_service(db).get_attempt(
        actor=actor, quiz_id=quiz_id, attempt_id=attempt_id
    )
    return AttemptResponse(
        attempt_id=attempt.id,
        quiz_id=attempt.quiz_id,
        learner_id=attempt.learner_id,
        score=attempt.score,
        submitted_at=attempt.submitted_at,
        correct_answers=correct_answers,
    )
