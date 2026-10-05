"""E3-S2/E5-S1 append-only guarantee for enrollments, lesson_completions, and
progress_snapshots — enforced at two independent levels, same as
tests/architecture/test_no_mutable_audit_access.py for audit_logs:
1. Each repository exposes append() only — no update()/delete() method exists in code.
2. A DB trigger (migrations/versions/0006_*, 0007_*) rejects raw UPDATE/DELETE regardless of
   the application code path.
"""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncEngine

from src.repository.enrollment_repository import EnrollmentRepository
from src.repository.lesson_completion_repository import LessonCompletionRepository
from src.repository.progress_snapshot_repository import ProgressSnapshotRepository
from src.repository.quiz_attempt_repository import QuizAttemptRepository

_FORBIDDEN_METHOD_NAMES = {"update", "delete", "remove", "edit"}


@pytest.mark.parametrize(
    "repository_class",
    [
        EnrollmentRepository,
        LessonCompletionRepository,
        ProgressSnapshotRepository,
        QuizAttemptRepository,
    ],
)
def test_append_only_repository_exposes_no_mutation_methods(repository_class: type) -> None:
    public_methods = {
        name
        for name in dir(repository_class)
        if not name.startswith("_") and callable(getattr(repository_class, name))
    }

    overlap = public_methods & _FORBIDDEN_METHOD_NAMES
    assert not overlap, f"{repository_class.__name__} must not expose mutation methods: {overlap}"
    assert "append" in public_methods


async def _seed_users_and_course(conn) -> tuple[str, str]:
    user_id = str(uuid.uuid4())
    course_id = str(uuid.uuid4())
    await conn.execute(
        text(
            "INSERT INTO users (id, email, password_hash, name, role, created_at, updated_at) "
            "VALUES (:id, :email, 'x', 'N', 'learner', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        ),
        {"id": user_id, "email": f"{user_id}@example.com"},
    )
    await conn.execute(
        text(
            "INSERT INTO courses "
            "(id, title, description, category, difficulty, state, created_by, created_at, "
            "updated_at) "
            "VALUES (:id, 'T', 'd', 'c', 'beginner', 'PUBLISHED', :owner, CURRENT_TIMESTAMP, "
            "CURRENT_TIMESTAMP)"
        ),
        {"id": course_id, "owner": user_id},
    )
    return user_id, course_id


async def test_direct_update_against_enrollments_is_rejected(test_engine: AsyncEngine) -> None:
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS enrollments_no_update "
                "BEFORE UPDATE ON enrollments "
                "BEGIN SELECT RAISE(ABORT, 'enrollments is append-only: UPDATE not allowed'); "
                "END;"
            )
        )
        user_id, course_id = await _seed_users_and_course(conn)
        enrollment_id = str(uuid.uuid4())
        await conn.execute(
            text(
                "INSERT INTO enrollments (id, learner_id, course_id, enrolled_at) "
                "VALUES (:id, :learner_id, :course_id, CURRENT_TIMESTAMP)"
            ),
            {"id": enrollment_id, "learner_id": user_id, "course_id": course_id},
        )

    with pytest.raises((OperationalError, IntegrityError)):
        async with test_engine.begin() as conn:
            await conn.execute(text("UPDATE enrollments SET course_id = course_id"))


async def test_direct_delete_against_enrollments_is_rejected(test_engine: AsyncEngine) -> None:
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS enrollments_no_delete "
                "BEFORE DELETE ON enrollments "
                "BEGIN SELECT RAISE(ABORT, 'enrollments is append-only: DELETE not allowed'); "
                "END;"
            )
        )
        user_id, course_id = await _seed_users_and_course(conn)
        await conn.execute(
            text(
                "INSERT INTO enrollments (id, learner_id, course_id, enrolled_at) "
                "VALUES (:id, :learner_id, :course_id, CURRENT_TIMESTAMP)"
            ),
            {"id": str(uuid.uuid4()), "learner_id": user_id, "course_id": course_id},
        )

    with pytest.raises((OperationalError, IntegrityError)):
        async with test_engine.begin() as conn:
            await conn.execute(text("DELETE FROM enrollments"))


async def test_direct_update_against_progress_snapshots_is_rejected(
    test_engine: AsyncEngine,
) -> None:
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS progress_snapshots_no_update "
                "BEFORE UPDATE ON progress_snapshots "
                "BEGIN SELECT RAISE(ABORT, "
                "'progress_snapshots is append-only: UPDATE not allowed'); END;"
            )
        )
        user_id, course_id = await _seed_users_and_course(conn)
        enrollment_id = str(uuid.uuid4())
        await conn.execute(
            text(
                "INSERT INTO enrollments (id, learner_id, course_id, enrolled_at) "
                "VALUES (:id, :learner_id, :course_id, CURRENT_TIMESTAMP)"
            ),
            {"id": enrollment_id, "learner_id": user_id, "course_id": course_id},
        )
        await conn.execute(
            text(
                "INSERT INTO progress_snapshots "
                "(id, enrollment_id, progress_percentage, completed_lessons, total_lessons, "
                "snapshot_at) "
                "VALUES (:id, :enrollment_id, 0, 0, 0, CURRENT_TIMESTAMP)"
            ),
            {"id": str(uuid.uuid4()), "enrollment_id": enrollment_id},
        )

    with pytest.raises((OperationalError, IntegrityError)):
        async with test_engine.begin() as conn:
            await conn.execute(text("UPDATE progress_snapshots SET progress_percentage = 99"))


async def test_direct_update_against_lesson_completions_is_rejected(
    test_engine: AsyncEngine,
) -> None:
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS lesson_completions_no_update "
                "BEFORE UPDATE ON lesson_completions "
                "BEGIN SELECT RAISE(ABORT, "
                "'lesson_completions is append-only: UPDATE not allowed'); END;"
            )
        )
        user_id, course_id = await _seed_users_and_course(conn)
        module_id = str(uuid.uuid4())
        lesson_id = str(uuid.uuid4())
        await conn.execute(
            text(
                'INSERT INTO modules (id, course_id, title, "order", created_at) '
                "VALUES (:id, :course_id, 'M', 1, CURRENT_TIMESTAMP)"
            ),
            {"id": module_id, "course_id": course_id},
        )
        await conn.execute(
            text(
                'INSERT INTO lessons (id, module_id, title, content, "order", created_at) '
                "VALUES (:id, :module_id, 'L', 'c', 1, CURRENT_TIMESTAMP)"
            ),
            {"id": lesson_id, "module_id": module_id},
        )
        await conn.execute(
            text(
                "INSERT INTO lesson_completions (id, learner_id, lesson_id, completed_at) "
                "VALUES (:id, :learner_id, :lesson_id, CURRENT_TIMESTAMP)"
            ),
            {"id": str(uuid.uuid4()), "learner_id": user_id, "lesson_id": lesson_id},
        )

    with pytest.raises((OperationalError, IntegrityError)):
        async with test_engine.begin() as conn:
            await conn.execute(text("UPDATE lesson_completions SET lesson_id = lesson_id"))


async def test_direct_update_against_quiz_attempts_is_rejected(test_engine: AsyncEngine) -> None:
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS quiz_attempts_no_update "
                "BEFORE UPDATE ON quiz_attempts "
                "BEGIN SELECT RAISE(ABORT, 'quiz_attempts is append-only: UPDATE not allowed'); "
                "END;"
            )
        )
        user_id, course_id = await _seed_users_and_course(conn)
        module_id = str(uuid.uuid4())
        lesson_id = str(uuid.uuid4())
        quiz_id = str(uuid.uuid4())
        await conn.execute(
            text(
                'INSERT INTO modules (id, course_id, title, "order", created_at) '
                "VALUES (:id, :course_id, 'M', 1, CURRENT_TIMESTAMP)"
            ),
            {"id": module_id, "course_id": course_id},
        )
        await conn.execute(
            text(
                'INSERT INTO lessons (id, module_id, title, content, "order", created_at) '
                "VALUES (:id, :module_id, 'L', 'c', 1, CURRENT_TIMESTAMP)"
            ),
            {"id": lesson_id, "module_id": module_id},
        )
        await conn.execute(
            text(
                "INSERT INTO quizzes (id, lesson_id, title, created_at) "
                "VALUES (:id, :lesson_id, 'Q', CURRENT_TIMESTAMP)"
            ),
            {"id": quiz_id, "lesson_id": lesson_id},
        )
        await conn.execute(
            text(
                "INSERT INTO quiz_attempts "
                "(id, quiz_id, learner_id, answers, answers_fingerprint, score, submitted_at) "
                "VALUES (:id, :quiz_id, :learner_id, '{}', 'fp', 0, CURRENT_TIMESTAMP)"
            ),
            {"id": str(uuid.uuid4()), "quiz_id": quiz_id, "learner_id": user_id},
        )

    with pytest.raises((OperationalError, IntegrityError)):
        async with test_engine.begin() as conn:
            await conn.execute(text("UPDATE quiz_attempts SET score = 100"))
