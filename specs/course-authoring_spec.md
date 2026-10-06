# Feature Spec — Course Authoring

Covers **AC-02** (Course Creation), **AC-03** (Content Authoring), **AC-04** (Course Publication), **AC-08** (State Machine Enforcement). Full AC text and NFR cross-references live in [`app_spec.md`](app_spec.md); this file adds the implementation-level detail for this feature slice.

## Scope

Instructors create courses in `DRAFT`, add modules and lessons, then publish. Admins unpublish/archive. State transitions are validated server-side regardless of what the UI allows.

## Acceptance Criteria → Implementation

| AC | Story | Service | Router | Tests |
|---|---|---|---|---|
| AC-02 | E2-S1 | `backend/src/service/course_service.py` (`create_course`) | `backend/src/api/routers/courses_router.py` | `backend/tests/integration/test_course_creation.py` |
| AC-03 | E2-S2 | `course_service.py` (`add_module`, `add_lesson`) | `courses_router.py`, `modules_router.py`, `lessons_router.py` | `backend/tests/integration/test_course_authoring.py` |
| AC-04 | E2-S3 | `backend/src/service/course_state_service.py` | `courses_router.py` (`PATCH .../state`) | `backend/tests/integration/test_course_state_machine.py`, `e2e/course-lifecycle.spec.ts` |
| AC-08 | E2-S3 | `course_state_service.py` — `_VALID_TRANSITIONS`, `_ADMIN_ONLY_TARGETS` | same | same |

## Domain Rules (see `docs/architecture.md` for the full layered design)

- Course must have ≥1 module with ≥1 lesson before publication, or `COURSE_NOT_PUBLISHABLE` (409) — this error code was deliberately chosen over an earlier BRD draft's `COURSE_NOT_READY_FOR_PUBLICATION` because `specs/design/api-contracts.md` is the authoritative, later-stage contract.
- Valid transitions only: `DRAFT → PUBLISHED → UNPUBLISHED → ARCHIVED`. No skipping, no reversing. Invalid transitions raise `InvalidCourseStateTransitionException` (409).
- **Publish is owner-only** (the creating instructor, not admin). **Unpublish/archive is admin-only** (not the owning instructor). This asymmetry is intentional, not a bug — see `AuthorizationService.require_strict_owner` vs `require_role(ADMIN)` usage in `course_state_service.py`.
- Instructors can only edit/publish courses they created (`require_strict_owner`, admin does NOT bypass this one).

## Known Gap

`GET /api/courses/mine` was added during the Group E backend gap-fix pass (not in the original design) because no endpoint existed for an instructor to list their own courses across all states — only the public PUBLISHED-only catalog existed. See `docs/knowledge-deposits.md`.
