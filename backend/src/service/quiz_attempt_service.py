"""Quiz submission and deterministic grading (E4-S2).

Depends on repository/, types/, config/, and quiz_service (service-layer, for
get_quiz_with_course_or_404 — the same quiz->lesson->module->course resolution QuizService uses
for authoring).
"""

import hashlib
import json
import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.course_repository import CourseRepository
from src.repository.enrollment_repository import EnrollmentRepository
from src.repository.lesson_repository import LessonRepository
from src.repository.models import Question, QuizAttempt
from src.repository.module_repository import ModuleRepository
from src.repository.question_repository import QuestionRepository
from src.repository.quiz_attempt_repository import QuizAttemptRepository
from src.repository.quiz_repository import QuizRepository
from src.service.authorization_service import AuthenticatedActor, AuthorizationService
from src.service.quiz_service import QuizWithCourse, get_quiz_with_course_or_404
from src.types.enums import QuestionType, Role
from src.types.errors import (
    AttemptNotFoundException,
    ForbiddenResourceAccessException,
    MissingFieldException,
    NotEnrolledException,
    QuizNotReadyException,
)


def compute_quiz_score(correct_count: int, total_questions: int) -> int:
    """NFR-01 (docs/knowledge-deposits.md "Quiz Grading Determinism"): deterministic integer
    arithmetic, no floating-point division anywhere in the scoring path. `total_questions` is
    guaranteed > 0 by the QUIZ_NOT_READY check in submit_attempt()."""
    return (correct_count * 100) // total_questions


def _fingerprint(answers: dict[str, object]) -> str:
    """sha256 of the canonicalized `answers` payload — the idempotency key behind
    QuizAttemptRepository's UNIQUE(quiz_id, learner_id, answers_fingerprint) constraint."""
    canonical = json.dumps(answers, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


def _is_correct(question: Question, submitted: object) -> bool:
    if question.type == QuestionType.TRUE_FALSE:
        return str(submitted).lower() == question.correct_answer
    return str(submitted) == question.correct_answer


def _wrong_answer_corrections(
    questions: list[Question], answers: dict[str, object]
) -> dict[str, str]:
    """Reveals `correct_answer` only for questions the learner answered incorrectly — this is
    the full extent of what api-contracts.md's "post-submission reveal" (E4-S2 AC6) and the
    validated E4-S2 quiz-taking mockup actually show (a per-option "Your answer / Correct" tag
    next to the choice the learner made, not a dump of the whole answer key).

    Never includes a question the learner left unanswered: `answers.get(question_id)` is None
    for those, so they are skipped entirely — this is the fix for the answer-key leak where a
    blank/garbage submission previously got every question's correct_answer back regardless.
    Never includes a question answered correctly either: the learner's own correct choice
    already tells them the answer, and separately echoing it back would leak unearned
    information about adjacent questions across a multi-attempt quiz.
    """
    corrections: dict[str, str] = {}
    for question in questions:
        question_id = str(question.id)
        submitted = answers.get(question_id)
        if submitted is not None and not _is_correct(question, submitted):
            corrections[question_id] = question.correct_answer
    return corrections


@dataclass(frozen=True)
class AttemptResult:
    attempt: QuizAttempt
    created: bool
    correct_answers: dict[str, str]


class QuizAttemptService:
    def __init__(
        self,
        course_repository: CourseRepository,
        module_repository: ModuleRepository,
        lesson_repository: LessonRepository,
        quiz_repository: QuizRepository,
        question_repository: QuestionRepository,
        enrollment_repository: EnrollmentRepository,
        quiz_attempt_repository: QuizAttemptRepository,
    ) -> None:
        self._course_repository = course_repository
        self._module_repository = module_repository
        self._lesson_repository = lesson_repository
        self._quiz_repository = quiz_repository
        self._question_repository = question_repository
        self._enrollment_repository = enrollment_repository
        self._quiz_attempt_repository = quiz_attempt_repository

    async def submit_attempt(
        self, *, actor: AuthenticatedActor, quiz_id: uuid.UUID, answers: object | None
    ) -> AttemptResult:
        """E4-S2 AC1-AC6."""
        AuthorizationService.require_role(actor, Role.LEARNER)
        if not isinstance(answers, dict):
            raise MissingFieldException("answers")

        quiz_with_course = await self._resolve(quiz_id)
        enrollment = await self._enrollment_repository.get_by_learner_and_course(
            learner_id=actor.user_id, course_id=quiz_with_course.course.id
        )
        if enrollment is None:
            raise NotEnrolledException()

        questions = await self._question_repository.list_by_quiz(quiz_id)
        if not questions:
            raise QuizNotReadyException()

        correct_count = sum(
            1
            for question in questions
            if (submitted := answers.get(str(question.id))) is not None
            and _is_correct(question, submitted)
        )
        correct_answers = _wrong_answer_corrections(questions, answers)

        score = compute_quiz_score(correct_count, len(questions))
        attempt, created = await self._quiz_attempt_repository.append(
            quiz_id=quiz_id,
            learner_id=actor.user_id,
            answers=answers,
            answers_fingerprint=_fingerprint(answers),
            score=score,
        )
        return AttemptResult(attempt=attempt, created=created, correct_answers=correct_answers)

    async def get_attempt(
        self, *, actor: AuthenticatedActor, quiz_id: uuid.UUID, attempt_id: uuid.UUID
    ) -> tuple[QuizAttempt, dict[str, str]]:
        """E4-S2 AC6. Auth: learner (self, owner of the attempt) or instructor (owner)/admin."""
        quiz_with_course = await self._resolve(quiz_id)
        attempt = await self._quiz_attempt_repository.get_by_id(attempt_id)
        if attempt is None or attempt.quiz_id != quiz_id:
            raise AttemptNotFoundException()

        is_self = actor.user_id == attempt.learner_id
        is_owning_instructor = (
            actor.role == Role.INSTRUCTOR and actor.user_id == quiz_with_course.course.created_by
        )
        # Admin may view any attempt's result, including its score and wrong-answer corrections
        # (support/compliance review use cases — an admin investigating a learner complaint or
        # auditing a grading dispute needs to see exactly what that learner saw). This is
        # intentionally broader than AnalyticsService.get_course_analytics(), which requires
        # strict course ownership with no admin bypass: a single attempt's result is one
        # learner's data, whereas course-wide analytics aggregate every enrolled learner's
        # progress — the more sensitive the aggregate, the stricter the gate.
        is_admin = actor.role == Role.ADMIN
        if not (is_self or is_owning_instructor or is_admin):
            raise ForbiddenResourceAccessException()

        questions = await self._question_repository.list_by_quiz(quiz_id)
        correct_answers = _wrong_answer_corrections(questions, attempt.answers)
        return attempt, correct_answers

    async def list_attempts(
        self,
        *,
        actor: AuthenticatedActor,
        quiz_id: uuid.UUID,
        learner_id: uuid.UUID | None,
        best: bool,
    ) -> list[QuizAttempt]:
        """E4-S2 AC4. Learner sees only their own attempts; instructor (owner)/admin may pass
        `learner_id` to inspect a specific learner's history."""
        quiz_with_course = await self._resolve(quiz_id)

        if actor.role == Role.LEARNER:
            if learner_id is not None and learner_id != actor.user_id:
                raise ForbiddenResourceAccessException()
            effective_learner_id = actor.user_id
        else:
            if learner_id is None:
                raise MissingFieldException("learner_id")
            if actor.role == Role.INSTRUCTOR:
                AuthorizationService.require_strict_owner(actor, quiz_with_course.course.created_by)
            effective_learner_id = learner_id

        if best:
            best_attempt = await self._quiz_attempt_repository.get_best(
                quiz_id=quiz_id, learner_id=effective_learner_id
            )
            return [best_attempt] if best_attempt is not None else []
        return await self._quiz_attempt_repository.list_by_quiz_and_learner(
            quiz_id=quiz_id, learner_id=effective_learner_id
        )

    async def _resolve(self, quiz_id: uuid.UUID) -> QuizWithCourse:
        return await get_quiz_with_course_or_404(
            quiz_repository=self._quiz_repository,
            lesson_repository=self._lesson_repository,
            module_repository=self._module_repository,
            course_repository=self._course_repository,
            quiz_id=quiz_id,
        )


def build_quiz_attempt_service(session: AsyncSession) -> QuizAttemptService:
    """Factory used by the API layer so routers depend on service/, never repository/ directly
    (specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere")."""
    return QuizAttemptService(
        CourseRepository(session),
        ModuleRepository(session),
        LessonRepository(session),
        QuizRepository(session),
        QuestionRepository(session),
        EnrollmentRepository(session),
        QuizAttemptRepository(session),
    )
