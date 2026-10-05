"""POST .../quiz, GET /quizzes/{id}, POST /quizzes/{id}/questions, GET /quizzes/{id}/questions
(E4-S1)."""

import uuid

from fastapi import APIRouter

from src.api.deps import CurrentUser, DbSession, OptionalUser
from src.api.schemas.quiz_schemas import (
    CreateQuestionRequest,
    CreateQuizRequest,
    QuestionListItem,
    QuestionListResponse,
    QuestionResponse,
    QuizResponse,
)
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
