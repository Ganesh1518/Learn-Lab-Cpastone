"""Reproduces and guards against the duplicate-quiz-attempt race: concurrent identical
submissions for the same learner+quiz must create exactly one attempt row, while concurrent
submissions with genuinely different answers must each succeed — same
asyncio.sleep(0)-yielding test-double pattern as
tests/unit/test_enrollment_concurrency.py's _YieldingEnrollmentRepository. A real *concurrent*
SQLite session test is deliberately avoided for the same reason documented there: aiosqlite +
StaticPool share one underlying DBAPI connection, so genuinely concurrent writes against it are
an infrastructure limitation of the test harness, not something this test should exercise.
test_repository_append_is_idempotent_against_a_sequential_retry instead verifies the real
UNIQUE(quiz_id, learner_id, answers_fingerprint) constraint directly, sequentially.
"""

import asyncio
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import async_sessionmaker

from src.repository.course_repository import CourseRepository
from src.repository.enrollment_repository import EnrollmentRepository
from src.repository.lesson_repository import LessonRepository
from src.repository.models import QuizAttempt
from src.repository.module_repository import ModuleRepository
from src.repository.question_repository import QuestionRepository
from src.repository.quiz_attempt_repository import QuizAttemptRepository
from src.repository.quiz_repository import QuizRepository
from src.service.authorization_service import AuthenticatedActor
from src.service.quiz_attempt_service import QuizAttemptService, _fingerprint
from src.types.enums import CourseState, Difficulty, QuestionType, Role

CONCURRENT_ATTEMPTS = 10


class _YieldingQuizAttemptRepository:
    """In-memory stand-in for QuizAttemptRepository.append() that genuinely yields to the event
    loop (mirroring a real DB round-trip's I/O wait) before checking for a duplicate fingerprint,
    so concurrent QuizAttemptService.submit_attempt() calls actually interleave instead of
    running to completion back-to-back within a single scheduler tick."""

    def __init__(self) -> None:
        self._rows: dict[tuple[uuid.UUID, uuid.UUID, str], QuizAttempt] = {}

    async def append(
        self,
        *,
        quiz_id: uuid.UUID,
        learner_id: uuid.UUID,
        answers: dict[str, object],
        answers_fingerprint: str,
        score: int,
    ) -> tuple[QuizAttempt, bool]:
        """The single `await` below stands in for the one DB round-trip the real SAVEPOINT
        insert makes; the check-and-insert itself is synchronous and therefore cannot be
        preempted mid-way (same reasoning as EnrollmentRepository's real
        INSERT...SELECT — a second `await` between the check and the write would reintroduce
        the TOCTOU gap the real repository's single-statement design closes)."""
        await asyncio.sleep(0)
        key = (quiz_id, learner_id, answers_fingerprint)
        if key in self._rows:
            return self._rows[key], False
        attempt = QuizAttempt(
            id=uuid.uuid4(),
            quiz_id=quiz_id,
            learner_id=learner_id,
            answers=answers,
            answers_fingerprint=answers_fingerprint,
            score=score,
            submitted_at=datetime.now(UTC),
        )
        self._rows[key] = attempt
        return attempt, True


async def _seed_ready_quiz(
    session_factory: async_sessionmaker,
) -> tuple[uuid.UUID, AuthenticatedActor]:
    """A PUBLISHED course with one quiz, one TRUE_FALSE question, and one enrolled learner."""
    async with session_factory() as session:
        course_repository = CourseRepository(session)
        module_repository = ModuleRepository(session)
        lesson_repository = LessonRepository(session)
        quiz_repository = QuizRepository(session)
        question_repository = QuestionRepository(session)
        enrollment_repository = EnrollmentRepository(session)

        instructor_id = uuid.uuid4()
        course = await course_repository.create(
            title="Race Quiz Course",
            description="d",
            category="c",
            difficulty=Difficulty.BEGINNER,
            created_by=instructor_id,
        )
        module = await module_repository.create(course_id=course.id, title="M1", order=1)
        lesson = await lesson_repository.create(
            module_id=module.id, title="L1", content="c", order=1
        )
        quiz = await quiz_repository.create(lesson_id=lesson.id, title="Quiz")
        await question_repository.create(
            quiz_id=quiz.id,
            type_=QuestionType.TRUE_FALSE,
            text="Q1",
            options=None,
            correct_answer="true",
            order=1,
        )
        await course_repository.update_state(course.id, CourseState.PUBLISHED)

        learner_id = uuid.uuid4()
        await enrollment_repository.append(learner_id=learner_id, course_id=course.id)
        await session.commit()

        actor = AuthenticatedActor(user_id=learner_id, email="racer@example.com", role=Role.LEARNER)
        return quiz.id, actor


async def test_concurrent_identical_submissions_create_exactly_one_attempt(
    session_factory: async_sessionmaker,
) -> None:
    """E4-S2 Notes: "identical submission requests return same attempt result (no duplicate
    attempt creation)" must hold even when the identical requests race each other."""
    quiz_id, actor = await _seed_ready_quiz(session_factory)
    fake_quiz_attempt_repository = _YieldingQuizAttemptRepository()

    async def attempt() -> uuid.UUID:
        async with session_factory() as session:
            service = QuizAttemptService(
                CourseRepository(session),
                ModuleRepository(session),
                LessonRepository(session),
                QuizRepository(session),
                QuestionRepository(session),
                EnrollmentRepository(session),
                fake_quiz_attempt_repository,  # type: ignore[arg-type]
            )
            result = await service.submit_attempt(actor=actor, quiz_id=quiz_id, answers={})
            return result.attempt.id

    attempt_ids = await asyncio.gather(*(attempt() for _ in range(CONCURRENT_ATTEMPTS)))

    assert len(set(attempt_ids)) == 1, (
        "expected exactly one distinct attempt id across all concurrent identical "
        f"submissions, got {len(set(attempt_ids))} — the idempotency race was not closed"
    )


async def test_concurrent_distinct_submissions_each_create_their_own_attempt(
    session_factory: async_sessionmaker,
) -> None:
    """Multi-attempt is explicitly allowed (E4-S2 Notes) — concurrent submissions with
    genuinely different answers must never be deduplicated against each other."""
    quiz_id, actor = await _seed_ready_quiz(session_factory)
    fake_quiz_attempt_repository = _YieldingQuizAttemptRepository()

    async def attempt(variant: int) -> uuid.UUID:
        async with session_factory() as session:
            service = QuizAttemptService(
                CourseRepository(session),
                ModuleRepository(session),
                LessonRepository(session),
                QuizRepository(session),
                QuestionRepository(session),
                EnrollmentRepository(session),
                fake_quiz_attempt_repository,  # type: ignore[arg-type]
            )
            result = await service.submit_attempt(
                actor=actor, quiz_id=quiz_id, answers={"variant": variant}
            )
            return result.attempt.id

    attempt_ids = await asyncio.gather(*(attempt(i) for i in range(CONCURRENT_ATTEMPTS)))

    assert len(set(attempt_ids)) == CONCURRENT_ATTEMPTS


async def test_repository_append_is_idempotent_against_a_sequential_retry(
    session_factory: async_sessionmaker,
) -> None:
    """Verifies the real DB-level UNIQUE(quiz_id, learner_id, answers_fingerprint) constraint —
    not just the fake-repository test above — by calling the real QuizAttemptRepository.append()
    twice in a row with the same fingerprint."""
    quiz_id, actor = await _seed_ready_quiz(session_factory)
    answers: dict[str, object] = {"q": True}
    fingerprint = _fingerprint(answers)

    async with session_factory() as session:
        repository = QuizAttemptRepository(session)

        first, first_created = await repository.append(
            quiz_id=quiz_id,
            learner_id=actor.user_id,
            answers=answers,
            answers_fingerprint=fingerprint,
            score=100,
        )
        second, second_created = await repository.append(
            quiz_id=quiz_id,
            learner_id=actor.user_id,
            answers=answers,
            answers_fingerprint=fingerprint,
            score=100,
        )

        assert first_created is True
        assert second_created is False
        assert first.id == second.id

        all_attempts = await repository.list_by_quiz_and_learner(
            quiz_id=quiz_id, learner_id=actor.user_id
        )
        assert len(all_attempts) == 1
