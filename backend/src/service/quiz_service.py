"""Quiz authoring: create quizzes, add/list questions (E4-S1).

Depends on repository/, types/, config/.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.course_repository import CourseRepository
from src.repository.lesson_repository import LessonRepository
from src.repository.models import Course, Question, Quiz
from src.repository.module_repository import ModuleRepository
from src.repository.question_repository import QuestionRepository
from src.repository.quiz_repository import QuizRepository
from src.service.authorization_service import AuthenticatedActor, AuthorizationService
from src.types.enums import CourseState, QuestionType
from src.types.errors import (
    CourseNotEditableException,
    CourseNotFoundException,
    InvalidQuestionTypeException,
    LessonNotFoundException,
    MissingFieldException,
    ModuleNotFoundException,
    QuizNotFoundException,
)

_MCQ_OPTION_COUNT = 4


@dataclass(frozen=True)
class QuizWithCourse:
    quiz: Quiz
    course: Course


class QuizService:
    def __init__(
        self,
        course_repository: CourseRepository,
        module_repository: ModuleRepository,
        lesson_repository: LessonRepository,
        quiz_repository: QuizRepository,
        question_repository: QuestionRepository,
    ) -> None:
        self._course_repository = course_repository
        self._module_repository = module_repository
        self._lesson_repository = lesson_repository
        self._quiz_repository = quiz_repository
        self._question_repository = question_repository

    async def create_quiz(
        self,
        *,
        actor: AuthenticatedActor,
        course_id: uuid.UUID,
        lesson_id: uuid.UUID,
        title: str | None,
    ) -> Quiz:
        """E4-S1 AC1."""
        course = await self._get_course_or_404(course_id)
        lesson = await self._lesson_repository.get_by_id(lesson_id)
        if lesson is None:
            raise LessonNotFoundException()
        AuthorizationService.require_strict_owner(actor, course.created_by)
        if not title:
            raise MissingFieldException("title")
        if course.state != CourseState.DRAFT:
            raise CourseNotEditableException()

        return await self._quiz_repository.create(lesson_id=lesson_id, title=title)

    async def get_quiz(
        self, *, actor: AuthenticatedActor | None, quiz_id: uuid.UUID
    ) -> tuple[Quiz, int]:
        """E4-S1 AC5. Returns (quiz, question_count)."""
        quiz_with_course = await self._get_quiz_with_course_or_404(quiz_id)
        if quiz_with_course.course.state != CourseState.PUBLISHED:
            if actor is None:
                raise QuizNotFoundException()
            AuthorizationService.require_self_or_admin(actor, quiz_with_course.course.created_by)
        question_count = await self._quiz_repository.count_questions(quiz_id)
        return quiz_with_course.quiz, question_count

    async def add_question(
        self,
        *,
        actor: AuthenticatedActor,
        quiz_id: uuid.UUID,
        type_: str | None,
        text: str | None,
        options: list[str] | None,
        correct_answer: object | None,
        order: int | None,
    ) -> Question:
        """E4-S1 AC2, AC3, AC6."""
        quiz_with_course = await self._get_quiz_with_course_or_404(quiz_id)
        AuthorizationService.require_strict_owner(actor, quiz_with_course.course.created_by)
        if quiz_with_course.course.state != CourseState.DRAFT:
            raise CourseNotEditableException()
        if type_ is None:
            raise MissingFieldException("type")
        try:
            parsed_type = QuestionType(type_)
        except ValueError as exc:
            raise InvalidQuestionTypeException() from exc
        if not text:
            raise MissingFieldException("text")
        if order is None:
            raise MissingFieldException("order")
        if correct_answer is None:
            raise MissingFieldException("correct_answer")

        stored_options = self._validate_options(parsed_type, options)
        stored_answer = (
            str(correct_answer).lower()
            if parsed_type == QuestionType.TRUE_FALSE
            else str(correct_answer)
        )

        return await self._question_repository.create(
            quiz_id=quiz_id,
            type_=parsed_type,
            text=text,
            options=stored_options,
            correct_answer=stored_answer,
            order=order,
        )

    async def list_questions(
        self, *, actor: AuthenticatedActor, quiz_id: uuid.UUID
    ) -> list[Question]:
        """E4-S1 AC4. correct_answer is never included in this response (E4-S1 Notes).

        api-contracts.md requires auth for every caller (unlike the quiz-detail endpoint, which
        is public for PUBLISHED courses): "learner must be enrolled, or caller is owner/admin".
        Enrollment does not exist until Group C, so any authenticated caller is accepted for a
        PUBLISHED course's quiz for now; non-published courses still enforce strict owner/admin.
        """
        quiz_with_course = await self._get_quiz_with_course_or_404(quiz_id)
        if quiz_with_course.course.state != CourseState.PUBLISHED:
            AuthorizationService.require_self_or_admin(actor, quiz_with_course.course.created_by)
        return await self._question_repository.list_by_quiz(quiz_id)

    def _validate_options(self, type_: QuestionType, options: list[str] | None) -> list[str] | None:
        if type_ == QuestionType.TRUE_FALSE:
            return None
        if not options or len(options) != _MCQ_OPTION_COUNT:
            raise MissingFieldException("options")
        return options

    async def _get_course_or_404(self, course_id: uuid.UUID) -> Course:
        course = await self._course_repository.get_by_id(course_id)
        if course is None:
            raise CourseNotFoundException()
        return course

    async def _get_quiz_with_course_or_404(self, quiz_id: uuid.UUID) -> QuizWithCourse:
        quiz = await self._quiz_repository.get_by_id(quiz_id)
        if quiz is None:
            raise QuizNotFoundException()
        lesson = await self._lesson_repository.get_by_id(quiz.lesson_id)
        if lesson is None:
            # FK guarantees a lesson row exists for every quiz in normal operation; an
            # invariant violation here, not an expected "not found" input. `assert` would be
            # stripped under -O/PYTHONOPTIMIZE; raise explicitly so this fails loudly and
            # deterministically.
            raise LessonNotFoundException()
        module = await self._module_repository.get_by_id(lesson.module_id)
        if module is None:
            # Same invariant as above, one level up: a module row is guaranteed for every
            # lesson in normal operation.
            raise ModuleNotFoundException()
        course = await self._get_course_or_404(module.course_id)
        return QuizWithCourse(quiz=quiz, course=course)


def build_quiz_service(session: AsyncSession) -> QuizService:
    """Factory used by the API layer so routers depend on service/, never repository/ directly
    (specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere")."""
    return QuizService(
        CourseRepository(session),
        ModuleRepository(session),
        LessonRepository(session),
        QuizRepository(session),
        QuestionRepository(session),
    )
