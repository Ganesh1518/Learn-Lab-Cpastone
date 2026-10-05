"""Unit tests for quiz_attempt_service.py's pure grading/reveal functions (E4-S2 AC2, AC6, and
the answer-key-leak security fix)."""

import uuid

import pytest

from src.repository.models import Question
from src.service.quiz_attempt_service import _wrong_answer_corrections, compute_quiz_score
from src.types.enums import QuestionType


@pytest.mark.parametrize(
    ("correct", "total", "expected"),
    [
        (7, 10, 70),
        (0, 10, 0),
        (10, 10, 100),
        (2, 3, 66),  # floor division, not rounding — NFR-01 determinism
    ],
)
def test_compute_quiz_score_is_deterministic_integer_division(
    correct: int, total: int, expected: int
) -> None:
    assert compute_quiz_score(correct, total) == expected
    assert isinstance(compute_quiz_score(correct, total), int)


def _true_false_question(correct_answer: str = "true") -> Question:
    return Question(
        id=uuid.uuid4(),
        quiz_id=uuid.uuid4(),
        type=QuestionType.TRUE_FALSE,
        text="Q",
        options=None,
        correct_answer=correct_answer,
        order=1,
    )


def test_wrong_answer_corrections_includes_only_the_incorrect_question() -> None:
    wrong = _true_false_question(correct_answer="true")
    right = _true_false_question(correct_answer="true")
    answers = {str(wrong.id): False, str(right.id): True}

    corrections = _wrong_answer_corrections([wrong, right], answers)

    assert corrections == {str(wrong.id): "true"}


def test_wrong_answer_corrections_excludes_unanswered_questions() -> None:
    """Security fix: a blank/garbage submission must not leak every question's correct_answer."""
    unanswered = _true_false_question(correct_answer="true")
    answers: dict[str, object] = {}

    corrections = _wrong_answer_corrections([unanswered], answers)

    assert corrections == {}


def test_wrong_answer_corrections_excludes_correctly_answered_questions() -> None:
    question = _true_false_question(correct_answer="true")
    answers = {str(question.id): True}

    corrections = _wrong_answer_corrections([question], answers)

    assert corrections == {}


def test_wrong_answer_corrections_never_returns_the_full_answer_key() -> None:
    """Direct regression test for the BLOCK finding: for any mix of answered/unanswered
    questions, the result must never equal the full {question_id: correct_answer} map unless
    every single question was actually answered incorrectly."""
    questions = [_true_false_question(correct_answer="true") for _ in range(5)]
    full_answer_key = {str(q.id): q.correct_answer for q in questions}
    answers: dict[str, object] = {}  # garbage/blank submission

    corrections = _wrong_answer_corrections(questions, answers)

    assert corrections != full_answer_key
    assert corrections == {}
