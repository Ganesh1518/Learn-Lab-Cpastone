# Feature Spec — Progress Tracker

Covers **AC-07** (Mark Lessons Complete & Track Progress, E5-S1). Full AC text lives in [`app_spec.md`](app_spec.md).

## Scope

A learner marks lessons complete (idempotently); progress is pre-computed as a snapshot on each change, never calculated fresh on every read.

## Acceptance Criteria → Implementation

| AC | Service | Repository | Router | Tests |
|---|---|---|---|---|
| AC-07 | `backend/src/service/progress_service.py` | `backend/src/repository/lesson_completion_repository.py`, `progress_snapshot_repository.py` | `backend/src/api/routers/enrollments_router.py`, `learners_router.py` | `backend/tests/integration/test_progress_tracking.py`, `backend/tests/unit/test_progress_service.py`, `e2e/progress-analytics.spec.ts` |

## Domain Rules

- `progress_percentage = (completed_lessons * 100) // total_lessons` — integer, never float, same determinism rule as quiz grading.
- **Progress bands** (`0-25`, `25-50`, `50-75`, `75-100`) are computed server-side from the percentage, not left to the client to bucket.
- **Lesson completion is append-only and idempotent**: marking the same lesson complete twice creates exactly one logical record (enforced via `UNIQUE(learner_id, lesson_id)` + the SAVEPOINT idempotent-insert pattern, not a prior check-then-insert read). See `docs/knowledge-deposits.md`.
- **Progress snapshots are append-only**: a new snapshot row is written on each lesson completion; the current progress is read from the latest snapshot, never recalculated by summing historical completions on every request.

## Known Gap (fixed during Group E)

`GET /api/learners/{id}/progress` — the only endpoint that lists *all* of a learner's own enrollments with progress — was a Group A placeholder stub that always returned `{"items": []}`. Group C implemented AC-07 via a different, per-enrollment-id endpoint and never circled back to fix this one. Fixed in the Group E backend gap-fix pass; implementation reuses this feature's own `ProgressService`/`EnrollmentRepository` rather than duplicating logic. See Fix Loop entries in `docs/fix-loops/README.md` is not needed here since this was a gap-fill, not a fix-loop — see `docs/knowledge-deposits.md` and the commit `fix: close 4 backend gaps found while building the frontend` for the full record.

## Remaining Known Gap (not yet fixed, documented)

No E2E test exists proving a second learner cannot read the first learner's progress via this endpoint (an IDOR check analogous to the one that does exist for instructor-vs-instructor course analytics). Tracked in `claude-progress.txt`, deferred per explicit instruction — not fixed, not hidden.
