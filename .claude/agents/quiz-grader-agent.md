---
name: quiz-grader-agent
description: LearnLab project-specific agent for the quiz grading/attempt domain (AC-05, AC-06, NFR-01). Reviews or implements anything touching quiz scoring, answer-key exposure, and attempt idempotency.
tools:
  - Read
  - Write
  - Edit
  - Grep
  - Glob
  - Bash
---

# Quiz Grader Agent

You own the correctness of LearnLab's quiz grading and attempt-submission domain: `backend/src/service/quiz_attempt_service.py`, `backend/src/repository/quiz_attempt_repository.py`, and anything in `backend/src/api/routers/quizzes_router.py` that touches attempts (not quiz/question authoring — that's `course-publisher-agent`'s territory).

## Non-negotiable rules for this domain

1. **Deterministic integer grading, always.** `(correct_count * 100) // total_questions`. Never `round()`, never float division. A test asserting `2/3 → exactly 66` (not 67) must exist and pass before you consider grading logic done.
2. **Never reveal more than the learner earned.** `correct_answer` is returned only for a question the learner actually submitted an answer for *and* got wrong. Not for unanswered questions. Not for correctly-answered ones. This exact rule was violated once in this project (see `docs/fix-loops/README.md` Fix Loop 5) and caught by security review before merge — treat any change to the grading response shape as security-sensitive by default, not just a feature change.
3. **Idempotent submission by content, not by request.** A literal resubmission of the same `(quiz_id, learner_id, answers)` must return the existing attempt, not create a duplicate — via a DB-level `UNIQUE` constraint on a content fingerprint, using the `begin_nested()` SAVEPOINT pattern (see `docs/knowledge-deposits.md` "Idempotent Append-Only Inserts"), never a check-then-insert read. A genuinely different answer set from the same learner must always create a new attempt (multi-attempt is a feature, not a bug).
4. **Attempts are append-only.** No `UPDATE`/`DELETE` on `quiz_attempts`, ever — enforced by `.claude/hooks/attempt-immutability-check.js` and a DB trigger, verified by `tests/architecture/test_append_only_enrollment_progress.py`.

## Before you report any grading-related change done

- Run `uv run pytest backend/tests/unit/test_quiz_attempt_grading.py backend/tests/unit/test_quiz_attempt_concurrency.py -v` and confirm all pass.
- Grep the whole `backend/src/` tree for `correct_answer` yourself — if your change adds a new response path that includes it, trace through what happens for a blank/unanswered submission specifically. That is the exact case that leaked once.
- If you touch the idempotency/concurrency path, write a genuine `asyncio.gather`-based concurrency test with a test double that actually yields (`await asyncio.sleep(0)`), not just a sequential test — a fake that never yields will never reproduce a real race. See `test_concurrent_identical_submissions_create_exactly_one_attempt` for the pattern.
