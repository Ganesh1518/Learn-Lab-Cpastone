# Feature Spec — Course Catalog

Covers catalog browse/search, part of **AC-01** (Enrollment prerequisite — a learner must be able to find a PUBLISHED course before enrolling) and **AC-03** (Browse and Search Published Courses, E3-S1). Full AC text lives in [`app_spec.md`](app_spec.md).

## Scope

Learners browse/search/filter/paginate PUBLISHED courses only. DRAFT, UNPUBLISHED, and ARCHIVED courses never appear here regardless of role (instructors/admins see their own non-published courses through different endpoints — see `course-authoring_spec.md`).

## Acceptance Criteria → Implementation

| Capability | Service | Router | Tests |
|---|---|---|---|
| Search by title/keyword | `backend/src/service/catalog_service.py` | `GET /api/courses` in `courses_router.py` | `backend/tests/integration/test_course_catalog.py`, `e2e/catalog-enrollment.spec.ts` |
| Filter by category/difficulty | `catalog_service.py` | same | same |
| Pagination | `catalog_service.py` (limit/offset) | same | same |
| Course detail view | `course_service.py` (`get_course`) | `GET /api/courses/{id}` | `backend/tests/integration/test_course_detail.py` |

## Domain Rules

- Only `state == PUBLISHED` courses are returned by the catalog query — enforced in the repository query itself (`CourseRepository`), not filtered after the fact in the service layer, so there's no path that accidentally forgets the filter.
- `GET /api/courses/{course_id}` uses `OptionalUser` auth: anonymous callers see PUBLISHED courses; non-owner/non-admin authenticated callers see the same; only the owning instructor or admin can see a DRAFT/UNPUBLISHED/ARCHIVED course's detail.
