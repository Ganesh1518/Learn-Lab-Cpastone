# Feature Spec — Instructor & Admin Workbench

Covers **AC-09** (Instructor Progress Aggregation, E5-S2) and **AC-10** (Admin Catalog & Enrollment Management, E5-S2). Full AC text lives in [`app_spec.md`](app_spec.md).

## Scope

Instructors view progress-by-band for learners enrolled in *their own* courses only. Admins view system-wide enrollment/engagement analytics.

## Acceptance Criteria → Implementation

| AC | Service | Router | Tests |
|---|---|---|---|
| AC-09 | `backend/src/service/analytics_service.py` (`get_course_analytics`) | `GET /api/courses/{id}/analytics` in `courses_router.py` | `backend/tests/integration/test_instructor_analytics.py`, `e2e/progress-analytics.spec.ts` |
| AC-10 | `analytics_service.py` (`get_admin_analytics`, `get_admin_engagement`) | `GET /api/analytics`, `/api/analytics/engagement` in `admin_router.py` | `backend/tests/integration/test_admin_analytics.py`, `e2e/progress-analytics.spec.ts` (`test.fixme` — see Known Gap below) |

## Domain Rules

- **Instructor analytics: strict ownership, no admin bypass.** `get_course_analytics` uses `require_strict_owner`, not `require_self_or_admin` — this is a deliberate, documented asymmetry from most of the rest of the app (where admin generally can view anything): aggregated learner data across a whole course is treated as more sensitive than a single record, so even admin doesn't get a blanket bypass here. Verified by a dedicated test that an admin-without-ownership gets 403.
- **No N+1 queries:** `ProgressSnapshotRepository.list_latest_percentages()` uses a single query with a `MAX(snapshot_at)` subquery join, not a per-enrollment loop, to meet the BRD's <2s/<3s response-time NFRs.
- Admin's individual-attempt viewing (`GET /quizzes/{id}/attempts/{attempt_id}`) intentionally *does* allow an admin bypass (support/compliance use case — investigating one learner's submitted attempt), which is the opposite rule from course-level analytics. This is documented in a code comment in `quiz_attempt_service.py` precisely so a future refactor doesn't "fix" one rule to match the other incorrectly.

## Known Gap — `GET /api/admin/courses` (confirmed, not silently worked around)

`specs/design/api-contracts.md` specifies `GET /api/admin/courses` (admin-only, all states, with an `instructor_id` filter) as part of AC-10, but it was never implemented in `admin_router.py` — confirmed by direct inspection during the Group E backend gap-fix audit; `admin_router.py` only has `POST /users`, `PATCH /users/{id}/role`, `GET /analytics`, `GET /analytics/engagement`. The frontend's `AdminAnalyticsView.tsx` calls this endpoint in the same `Promise.all` as its other (working) calls, so the missing route's 404 fails the entire admin dashboard, not just one widget.

The corresponding E2E test is `test.fixme()`'d with a comment citing this exact gap rather than silently skipped or faked — see `e2e/progress-analytics.spec.ts`. This is the single highest-value remaining implementation gap in the project; implementing it would both close this spec's last item and un-skip the one failing E2E test.
