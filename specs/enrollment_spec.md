# Feature Spec — Enrollment

Covers **AC-01** (Learner Registration & Course Enrollment, E3-S2). Full AC text lives in [`app_spec.md`](app_spec.md).

## Scope

A learner enrolls in exactly one instance per PUBLISHED course. Enrollment is append-only and immutable.

## Acceptance Criteria → Implementation

| AC | Service | Repository | Router | Tests |
|---|---|---|---|---|
| AC-01 | `backend/src/service/enrollment_service.py` | `backend/src/repository/enrollment_repository.py` | `backend/src/api/routers/enrollments_router.py` | `backend/tests/integration/test_enrollment.py`, `backend/tests/unit/test_enrollment_concurrency.py`, `e2e/catalog-enrollment.spec.ts` |

## Domain Rules — Race Conditions Are the Point of This Spec

This feature has two hard concurrency requirements straight from the BRD, both verified with genuine `asyncio.gather`-based concurrency tests, not just sequential ones:

1. **Duplicate enrollment is rejected at the DB level**, not via a check-then-insert read. `EnrollmentRepository.append()` relies on a `UNIQUE(learner_id, course_id)` constraint; the service catches `IntegrityError` and maps it to `DuplicateEnrollmentException` (409). See `test_enrollment_unique_constraint_rejects_a_second_insert`.
2. **Course-state-at-enrollment-time is checked transactionally.** The PUBLISHED-state check and the insert are a single `INSERT ... SELECT` statement — there is no `await` gap between checking the course is PUBLISHED and writing the row, so a concurrent unpublish cannot land in the middle. See `test_concurrent_enrollment_never_admits_an_unpublished_course`.

Both patterns exist because a naive check-then-insert implementation (the obvious first approach) would have reintroduced the exact TOCTOU class of bug already found and fixed once in the login rate limiter — see `docs/knowledge-deposits.md`.

## Known Gap

`GET /api/learners/{id}/progress` (used to discover a learner's own enrollments) was a dead stub returning `{"items": []}` until the Group E backend gap-fix pass. See `progress-tracker_spec.md`.
