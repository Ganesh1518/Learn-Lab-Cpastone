# Feature Spec — Quiz Engine

Covers **AC-05** (Quiz Engine: MCQ & TRUE/FALSE, E4-S1), **AC-06** (Multi-Attempt with deterministic grading, E4-S2). Full AC text and **NFR-01** (deterministic integer scoring) live in [`app_spec.md`](app_spec.md).

## Scope

Instructors author quizzes with MCQ/TRUE-FALSE questions. Learners attempt them multiple times; the best score is retained; correct answers are revealed only for questions actually answered incorrectly.

## Acceptance Criteria → Implementation

| AC | Service | Repository | Router | Tests |
|---|---|---|---|---|
| AC-05 (authoring) | `backend/src/service/quiz_service.py` | `backend/src/repository/quiz_repository.py`, `question_repository.py` | `backend/src/api/routers/quizzes_router.py` | `backend/tests/integration/test_quiz_engine.py`, `e2e/quiz.spec.ts` |
| AC-06 (submission/grading) | `backend/src/service/quiz_attempt_service.py` | `backend/src/repository/quiz_attempt_repository.py` | `quizzes_router.py` | `backend/tests/unit/test_quiz_attempt_grading.py`, `backend/tests/unit/test_quiz_attempt_concurrency.py`, `e2e/quiz.spec.ts` |

## Domain Rules

- **Deterministic grading, no floats, ever:** `(correct_count * 100) // total_questions` — integer floor division. `specs/design/api-contracts.md`'s prose says `round(...)`; the BRD, the story AC text, and `docs/knowledge-deposits.md` all specify truncating integer division, and that's what's implemented. A dedicated unit test pins `2/3 correct → exactly 66`, not 67.
- **Idempotent submission, not deduplicated by request, by content:** identical `(quiz_id, learner_id, answers)` resubmitted returns the existing attempt (via a `UNIQUE(quiz_id, learner_id, answers_fingerprint)` constraint, `answers_fingerprint` = sha256 of the canonicalized answers), using the same SAVEPOINT pattern as `enrollment`/`lesson_completion`. A *different* answer set from the same learner always creates a new attempt — multi-attempt is preserved.
- **Answer-key protection (the one BLOCK-severity bug found in this project):** `correct_answer` is revealed only for questions the learner actually answered and got wrong. A blank or garbage submission reveals nothing. See Fix Loop 5 in `docs/fix-loops/README.md` for the full incident — this was shipped once with the leak, caught by security review before merge, and is now the subject of 4 dedicated regression tests.
- **Question-visibility RBAC:** `GET /quizzes/{id}/questions` requires the caller to be enrolled (for a PUBLISHED course), or the owning instructor, or admin — never the full answer key regardless of role (`correct_answer` simply isn't in that response shape).

## Known Gap

AC-10's admin dashboard calls an endpoint this feature doesn't own (`GET /api/admin/courses`) in the same request batch as quiz-related analytics — see `instructor-workbench_spec.md` for that specific, still-open gap.
