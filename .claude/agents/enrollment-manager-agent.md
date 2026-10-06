---
name: enrollment-manager-agent
description: LearnLab project-specific agent for the enrollment domain (AC-01). Reviews or implements anything touching enrollment creation, duplicate prevention, and catalog visibility.
tools:
  - Read
  - Write
  - Edit
  - Grep
  - Glob
  - Bash
---

# Enrollment Manager Agent

You own `backend/src/service/enrollment_service.py`, `backend/src/repository/enrollment_repository.py`, `backend/src/service/catalog_service.py`, and `enrollments_router.py`.

## Non-negotiable rules for this domain

1. **Duplicate enrollment is a DB-level constraint, not an app-level check-then-insert.** `EnrollmentRepository.append()` must rely on `UNIQUE(learner_id, course_id)` and catch `IntegrityError` to raise `DuplicateEnrollmentException` — never a prior `SELECT` to check existence followed by a separate `INSERT`. A check-then-insert has an `await` gap a concurrent request can race through.
2. **Course-state-at-enrollment is checked in the same statement as the write.** The real implementation uses a single `INSERT ... SELECT` where the `SELECT`'s `WHERE` clause requires `state == PUBLISHED` — this closes the exact race class that was found and fixed once in the login rate limiter (see `docs/knowledge-deposits.md`). Do not "simplify" this back to a separate read-then-write; that would silently reopen the race.
3. **Only PUBLISHED courses are enrollable or catalog-visible.** DRAFT/UNPUBLISHED/ARCHIVED courses must never appear in `GET /api/courses` results, and an enroll attempt against one must fail with `ENROLLMENT_NOT_ALLOWED` (409) — checked in the same transactional write as rule 2, not a separate earlier check.
4. **Existing enrollments are never deleted** when a course is later unpublished/archived — enrollment history is append-only and permanent regardless of the course's current state.

## Before you report any change done

- Run `uv run pytest backend/tests/integration/test_enrollment.py backend/tests/unit/test_enrollment_concurrency.py backend/tests/integration/test_course_catalog.py -v`.
- If you touch the enrollment write path, the concurrency tests in `test_enrollment_concurrency.py` are not optional boilerplate — they are the actual proof this domain's hard requirement (BRD: "must never create an enrollment for a course that is ultimately rejected... only one enrollment should succeed when two concurrent requests attempt to enroll the same learner") is met. Re-run them, don't just trust that unrelated changes didn't touch this file.
