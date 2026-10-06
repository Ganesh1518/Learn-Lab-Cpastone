"""Runs `alembic upgrade head` against a genuinely fresh SQLite file via subprocess.

Regression test for a bug where migrations 0004-0008 called op.create_unique_constraint()
directly, which emits an ALTER TABLE that SQLite's Alembic dialect cannot execute outside
batch mode (NotImplementedError). The test suite's own fixtures (tests/conftest.py) bypass
Alembic entirely via Base.metadata.create_all(), so they never caught this — only a real
`alembic upgrade head` run reproduces it.
"""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]


def test_alembic_upgrade_head_succeeds_on_fresh_sqlite_file(tmp_path: Path) -> None:
    db_path = tmp_path / "fresh_alembic_check.db"

    env = {
        **os.environ,
        "DATABASE_URL": f"sqlite+aiosqlite:///{db_path}",
        "JWT_SECRET": "test-secret-for-migration-check",
    }

    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, (
        f"alembic upgrade head failed:\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
    )
    assert db_path.exists()


def test_alembic_upgrade_head_creates_expected_unique_constraints(tmp_path: Path) -> None:
    db_path = tmp_path / "fresh_alembic_constraints.db"

    env = {
        **os.environ,
        "DATABASE_URL": f"sqlite+aiosqlite:///{db_path}",
        "JWT_SECRET": "test-secret-for-migration-check",
    }

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )

    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.cursor()
        for table, constraint_name in [
            ("modules", "uq_modules_course_id_order"),
            ("lessons", "uq_lessons_module_id_order"),
            ("questions", "uq_questions_quiz_id_order"),
            ("enrollments", "uq_enrollments_learner_id_course_id"),
            ("lesson_completions", "uq_lesson_completions_learner_id_lesson_id"),
            ("quiz_attempts", "uq_quiz_attempts_quiz_id_learner_id_answers_fingerprint"),
        ]:
            cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,))
            row = cursor.fetchone()
            assert row is not None, f"table {table} was not created"
            assert constraint_name in row[0], (
                f"expected constraint {constraint_name} not found in {table} schema: {row[0]}"
            )
    finally:
        connection.close()
