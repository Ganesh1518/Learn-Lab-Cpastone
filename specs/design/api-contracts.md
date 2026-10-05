# LearnLab — API Contracts

All endpoints are versionless under `/api` (MVP; no `/v1` prefix per app_spec scope). Base path
for all routes below is the deployed host root, e.g. `http://localhost:8000`.

## Conventions

**Authentication:** `Authorization: Bearer <JWT>` header. JWT claims: `user_id` (UUID), `email`
(string), `role` (`learner` | `instructor` | `admin`), `exp`. Endpoints marked **Auth: none**
accept unauthenticated requests; all others require a valid, unexpired token or return:

```json
401 Unauthorized
{ "error": { "code": "UNAUTHENTICATED", "message": "Missing or invalid bearer token", "details": {} } }
```

**Error envelope** (all 4xx/5xx responses):
```json
{ "error": { "code": "STRING_CONSTANT", "message": "human-readable", "details": {} } }
```

**Pagination** (list endpoints that support it): query params `page` (default 1), `limit`
(default 10, max 100). Response includes `items`, `page`, `limit`, `total_count`. (Chosen over
cursor-based pagination because `specs/stories/E3-S1.md` AC5 explicitly specifies
`?page=2&limit=10` with `total_count` in the response.)

**Correlation ID:** every response includes header `x-correlation-id` (generated if not supplied
on the request). NFR-06.

**Role shorthand:** "Instructor (owner)" means the authenticated user's `role=instructor` AND
they are the `created_by` of the referenced course. "Learner (self)" means the authenticated
user's `role=learner` AND they own the referenced enrollment/learner resource.

---

## Auth

### POST /api/auth/register
**Auth:** none
**Story:** E1-S1

Request body:
```json
{ "email": "string (valid email)", "password": "string (min 8 chars)", "name": "string" }
```

Response `201 Created`:
```json
{ "user_id": "uuid", "email": "string", "name": "string", "role": "learner", "created_at": "ISO-8601" }
```

Errors:
| Status | Code | Condition |
|---|---|---|
| 400 | `INVALID_EMAIL_FORMAT` | email malformed |
| 400 | `PASSWORD_TOO_SHORT` | password < 8 chars |
| 400 | `MISSING_FIELD` | email, password, or name absent |
| 400 | `DUPLICATE_EMAIL` | email already registered |

Rate limit: none (registration is not brute-forceable the way login is).

---

### POST /api/auth/login
**Auth:** none
**Story:** E1-S2

Request body:
```json
{ "email": "string", "password": "string" }
```

Response `200 OK`:
```json
{ "access_token": "jwt-string", "token_type": "bearer", "expires_in": 86400 }
```

Errors:
| Status | Code | Condition |
|---|---|---|
| 400 | `MISSING_FIELD` | email or password absent |
| 401 | `INVALID_CREDENTIALS` | wrong password OR unknown email (identical response, no user-existence disclosure) |
| 429 | `RATE_LIMITED` | more than 5 failed attempts for the same email+IP within 15 minutes |

Rate limit: 5 attempts / 15 min per (email, IP) pair, in-memory sliding window (see
`system-design.md` §8).

---

## Courses

### POST /api/courses
**Auth:** required, role=instructor
**Story:** E2-S1

Request body:
```json
{ "title": "string (>=3 chars)", "description": "string", "category": "string", "difficulty": "beginner|intermediate|advanced (default beginner)" }
```

Response `201 Created`:
```json
{ "course_id": "uuid", "title": "string", "description": "string", "category": "string", "difficulty": "string", "state": "DRAFT", "created_by": "uuid", "created_at": "ISO-8601", "updated_at": "ISO-8601" }
```

Errors:
| Status | Code | Condition |
|---|---|---|
| 400 | `MISSING_FIELD` | title, description, or category absent |
| 400 | `TITLE_TOO_SHORT` | title < 3 chars |
| 403 | `FORBIDDEN_RESOURCE_ACCESS` | caller role is not instructor |

---

### GET /api/courses
**Auth:** none (public catalog browsing, E3-S1 AC1)
**Story:** E3-S1

Query params: `search` (string, matches title/description case-insensitively), `category`
(string), `difficulty` (enum), `page` (int, default 1), `limit` (int, default 10).

Response `200 OK`:
```json
{
  "items": [
    { "course_id": "uuid", "title": "string", "description": "string", "category": "string",
      "difficulty": "string", "instructor_name": "string",
      "enrollment_button_enabled": true }
  ],
  "page": 1, "limit": 10, "total_count": 42
}
```

Only `state=PUBLISHED` courses are returned. No error cases beyond generic validation of `page`/
`limit` as positive integers (`400 INVALID_QUERY_PARAM`).

---

### GET /api/courses/{course_id}
**Auth:** none for PUBLISHED courses; required + ownership/admin for DRAFT/UNPUBLISHED/ARCHIVED
**Story:** implied by learner "view course before enrolling" and instructor "edit own course"
journeys (`learnlab-capstone-requirements.md`); not separately AC'd in the stories, documented here
to fill the REST gap — see `system-design.md` §6.3.

Response `200 OK`:
```json
{ "course_id": "uuid", "title": "string", "description": "string", "category": "string",
  "difficulty": "string", "state": "DRAFT|PUBLISHED|UNPUBLISHED|ARCHIVED",
  "created_by": "uuid", "created_at": "ISO-8601", "updated_at": "ISO-8601" }
```

Errors:
| Status | Code | Condition |
|---|---|---|
| 404 | `COURSE_NOT_FOUND` | no course with that id |
| 403 | `FORBIDDEN_RESOURCE_ACCESS` | course is not PUBLISHED and caller is neither the owning instructor nor admin |

---

### PATCH /api/courses/{course_id}/state
**Auth:** required. `PUBLISHED` target requires role=instructor (owner); `UNPUBLISHED`/`ARCHIVED`
targets require role=admin. See `system-design.md` §6.1 for the publish/unpublish role split.
**Story:** E2-S3

Request body:
```json
{ "state": "PUBLISHED|UNPUBLISHED|ARCHIVED" }
```

Response `200 OK`:
```json
{ "course_id": "uuid", "state": "string", "updated_at": "ISO-8601" }
```

Errors:
| Status | Code | Condition |
|---|---|---|
| 403 | `FORBIDDEN_RESOURCE_ACCESS` | caller is not the owning instructor (for PUBLISHED) or not admin (for UNPUBLISHED/ARCHIVED) |
| 409 | `INVALID_COURSE_STATE_TRANSITION` | target is not the single valid next state for the course's current state |
| 409 | `COURSE_NOT_PUBLISHABLE` | target=PUBLISHED but course has zero modules or zero lessons |

---

### GET /api/courses/{course_id}/learners
**Auth:** required, role=instructor (owner)
**Story:** E5-S2 AC2

Response `200 OK`:
```json
{ "items": [
    { "learner_id": "uuid", "email": "string", "name": "string",
      "current_progress_percentage": 42, "progress_band": "25-50",
      "enrollment_date": "ISO-8601" }
] }
```

Errors: `403 FORBIDDEN_RESOURCE_ACCESS` if caller is not the owning instructor.

---

### GET /api/courses/{course_id}/analytics
**Auth:** required, role=instructor (owner)
**Story:** E5-S2 AC1. Target response time < 3s for MVP dataset (NFR from E5-S2 AC5).

Response `200 OK`:
```json
{ "learner_count_by_band": { "0-25": 3, "25-50": 5, "50-75": 2, "75-100": 8 } }
```

Errors: `403 FORBIDDEN_RESOURCE_ACCESS` if caller is not the owning instructor.

---

## Modules

### POST /api/courses/{course_id}/modules
**Auth:** required, role=instructor (owner); course must be `state=DRAFT`
**Story:** E2-S2 AC1

Request body:
```json
{ "title": "string (>=2 chars)", "order": "integer" }
```

Response `201 Created`:
```json
{ "module_id": "uuid", "course_id": "uuid", "title": "string", "order": 1 }
```

Errors:
| Status | Code | Condition |
|---|---|---|
| 400 | `MISSING_FIELD` | title or order absent |
| 403 | `FORBIDDEN_RESOURCE_ACCESS` | caller is not the owning instructor |
| 409 | `COURSE_NOT_EDITABLE` | course state is not DRAFT |

---

### GET /api/courses/{course_id}/modules
**Auth:** none for PUBLISHED courses; owner/admin otherwise (mirrors course detail rule)
**Story:** E2-S2 AC3

Response `200 OK`:
```json
{ "items": [ { "module_id": "uuid", "course_id": "uuid", "title": "string", "order": 1 } ] }
```
Sorted by `order` ascending.

---

## Lessons

### POST /api/courses/{course_id}/modules/{module_id}/lessons
**Auth:** required, role=instructor (owner); course must be `state=DRAFT`
**Story:** E2-S2 AC2

Request body:
```json
{ "title": "string (>=2 chars)", "content": "string (plain/markdown text, may include URLs)", "order": "integer" }
```

Response `201 Created`:
```json
{ "lesson_id": "uuid", "module_id": "uuid", "title": "string", "content": "string", "order": 1 }
```

Errors:
| Status | Code | Condition |
|---|---|---|
| 400 | `MISSING_FIELD` | title, content, or order absent |
| 403 | `FORBIDDEN_RESOURCE_ACCESS` | caller is not the owning instructor |
| 409 | `COURSE_NOT_EDITABLE` | course state is not DRAFT |

---

### GET /api/courses/{course_id}/modules/{module_id}/lessons
**Auth:** none for PUBLISHED courses; owner/admin otherwise
**Story:** E2-S2 AC4

Response `200 OK`:
```json
{ "items": [ { "lesson_id": "uuid", "module_id": "uuid", "title": "string", "content": "string", "order": 1 } ] }
```
Sorted by `order` ascending. `content` is returned as-is (escaping/sanitization happens at render
time in the frontend, per E2-S2 Notes).

---

## Quizzes

### POST /api/courses/{course_id}/lessons/{lesson_id}/quiz
**Auth:** required, role=instructor (owner); course must be `state=DRAFT`
**Story:** E4-S1 AC1

Request body:
```json
{ "title": "string" }
```

Response `201 Created`:
```json
{ "quiz_id": "uuid", "lesson_id": "uuid", "title": "string", "question_count": 0 }
```

Errors: `403 FORBIDDEN_RESOURCE_ACCESS`, `409 COURSE_NOT_EDITABLE` (same semantics as modules).

---

### GET /api/quizzes/{quiz_id}
**Auth:** none for PUBLISHED courses; owner/admin otherwise
**Story:** E4-S1 AC5

Response `200 OK`:
```json
{ "quiz_id": "uuid", "lesson_id": "uuid", "title": "string", "question_count": 4 }
```
`question_count=0` signals an incomplete quiz that will block publication (E4-S1 Notes).

---

### POST /api/quizzes/{quiz_id}/questions
**Auth:** required, role=instructor (owner); course must be `state=DRAFT`
**Story:** E4-S1 AC2, AC3

Request body (MCQ):
```json
{ "type": "MCQ", "text": "string", "options": ["string", "string", "string", "string"], "correct_answer": "A", "order": 1 }
```
Request body (TRUE_FALSE):
```json
{ "type": "TRUE_FALSE", "text": "string", "correct_answer": true, "order": 1 }
```

Response `201 Created`:
```json
{ "question_id": "uuid", "quiz_id": "uuid", "type": "MCQ|TRUE_FALSE", "text": "string", "order": 1 }
```
Note: `correct_answer` is accepted on write but never returned by this endpoint or by
`GET /api/quizzes/{quiz_id}/questions` (E4-S1 Notes: "do NOT show correct answers until after
submission").

Errors:
| Status | Code | Condition |
|---|---|---|
| 400 | `MISSING_FIELD` | required fields absent for the given `type` |
| 400 | `INVALID_QUESTION_TYPE` | `type` not in {MCQ, TRUE_FALSE} |
| 403 | `FORBIDDEN_RESOURCE_ACCESS` | caller is not the owning instructor |
| 409 | `COURSE_NOT_EDITABLE` | course state is not DRAFT (includes "cannot edit quiz after publication", E4-S1 AC6) |

---

### GET /api/quizzes/{quiz_id}/questions
**Auth:** required (learner must be enrolled, or caller is owner/admin)
**Story:** E4-S1 AC4

Response `200 OK`:
```json
{ "items": [ { "question_id": "uuid", "type": "MCQ|TRUE_FALSE", "text": "string", "options": ["A","B","C","D"], "order": 1 } ] }
```
Sorted by `order` ascending. `correct_answer` omitted.

---

### POST /api/quizzes/{quiz_id}/attempts
**Auth:** required, role=learner, must hold an active enrollment in the quiz's course
**Story:** E4-S2 AC1

Request body:
```json
{ "answers": { "question_id (uuid)": "answer (option letter or boolean)" } }
```

Response `201 Created`:
```json
{
  "attempt_id": "uuid", "quiz_id": "uuid", "learner_id": "uuid",
  "score": 70, "submitted_at": "ISO-8601",
  "correct_answers": { "question_id (uuid)": "answer" }
}
```
`score` = `round((correct_count / total_questions) * 100)` using integer arithmetic (NFR-01).
`correct_answers` is populated only in this response and in
`GET /api/quizzes/{quiz_id}/attempts/{attempt_id}` (post-submission reveal, E4-S2 AC6).

Errors:
| Status | Code | Condition |
|---|---|---|
| 400 | `MISSING_FIELD` | `answers` absent or malformed |
| 403 | `NOT_ENROLLED` | learner has no enrollment in the quiz's course |
| 409 | `QUIZ_NOT_READY` | quiz has zero questions |

Idempotency: an identical `(quiz_id, learner_id, answers)` submitted twice within a short window
returns the existing attempt's result rather than creating a duplicate row (E4-S2 Notes).

---

### GET /api/quizzes/{quiz_id}/attempts
**Auth:** required. Learner sees only their own attempts; instructor (owner)/admin may pass
`learner_id` query param to inspect a specific learner's history (E4-S2 AC4, AC6 of app_spec AC-06).
**Story:** E4-S2 AC4

Query params: `learner_id` (uuid, required for instructor/admin; implicit=self for learners),
`best` (boolean, default false — when true, returns only the single highest-scoring attempt).

Response `200 OK`:
```json
{ "items": [ { "attempt_id": "uuid", "score": 70, "submitted_at": "ISO-8601" } ] }
```

Errors: `403 FORBIDDEN_RESOURCE_ACCESS` if a learner requests another learner's `learner_id`, or
an instructor who does not own the course requests it.

---

### GET /api/quizzes/{quiz_id}/attempts/{attempt_id}
**Auth:** required. Learner (self, owner of the attempt) or instructor (owner)/admin.
**Story:** E4-S2 AC6

Response `200 OK`:
```json
{ "attempt_id": "uuid", "quiz_id": "uuid", "learner_id": "uuid", "score": 70,
  "submitted_at": "ISO-8601",
  "correct_answers": { "question_id (uuid)": "answer" } }
```

Errors: `403 FORBIDDEN_RESOURCE_ACCESS`, `404 ATTEMPT_NOT_FOUND`.

---

## Enrollments

### POST /api/enrollments
**Auth:** required, role=learner
**Story:** E3-S2 AC1

Request body:
```json
{ "course_id": "uuid" }
```

Response `201 Created`:
```json
{ "enrollment_id": "uuid", "learner_id": "uuid", "course_id": "uuid", "enrolled_at": "ISO-8601" }
```

Errors:
| Status | Code | Condition |
|---|---|---|
| 403 | `FORBIDDEN_RESOURCE_ACCESS` | caller role is not learner |
| 404 | `COURSE_NOT_FOUND` | course_id does not exist |
| 409 | `ENROLLMENT_NOT_ALLOWED` | course state is not PUBLISHED |
| 409 | `DUPLICATE_ENROLLMENT` | learner already enrolled in this course |

Side effect: creates an initial `ProgressSnapshot` with `progress_percentage=0` in the same
transaction (E3-S2 AC4).

---

### GET /api/enrollments/{enrollment_id}/progress
**Auth:** required, learner (self, owner of enrollment) or owning instructor/admin
**Story:** E5-S1 AC3

Response `200 OK`:
```json
{ "enrollment_id": "uuid", "progress_percentage": 30, "progress_band": "25-50",
  "completed_lessons": 30, "total_lessons": 100 }
```

Errors: `403 FORBIDDEN_RESOURCE_ACCESS`, `404 ENROLLMENT_NOT_FOUND`.

---

### POST /api/enrollments/{enrollment_id}/lessons/{lesson_id}/complete
**Auth:** required, role=learner (self, owner of enrollment)
**Story:** E5-S1 AC1

Response `201 Created` (first time) or `200 OK` (already completed — idempotent, E5-S1 AC2):
```json
{ "completion_id": "uuid", "learner_id": "uuid", "lesson_id": "uuid", "completed_at": "ISO-8601" }
```

Errors: `403 FORBIDDEN_RESOURCE_ACCESS` (not the enrollment's learner), `404 LESSON_NOT_FOUND`.

Side effect: writes a new `ProgressSnapshot` row and an `audit_logs` entry (masked learner id) in
the same transaction (E5-S1 AC5, E5-S3 AC5).

---

## Learner Cross-Course View

### GET /api/learners/{learner_id}/progress
**Auth:** required, learner (self) or admin. Other learners/instructors get `403` — this is the
endpoint referenced by `specs/stories/E1-S3.md` AC1 as the RBAC violation example.
**Story:** E1-S3 AC1 (gap-filled; see `system-design.md` §6.3)

Response `200 OK`:
```json
{ "items": [
    { "course_id": "uuid", "course_title": "string", "enrollment_id": "uuid",
      "progress_percentage": 30, "progress_band": "25-50" }
] }
```

Errors: `403 FORBIDDEN_RESOURCE_ACCESS` if `learner_id` is not the caller and caller is not admin.

---

## Admin

### POST /api/admin/users
**Auth:** required, role=admin
**Story:** E1-S3 AC6 (admin user management)

Request body:
```json
{ "email": "string", "password": "string", "name": "string", "role": "learner|instructor|admin" }
```

Response `201 Created`: same shape as `POST /api/auth/register` response.

Errors: `403 ADMIN_ROLE_REQUIRED` (non-admin caller), `400 DUPLICATE_EMAIL`.

---

### PATCH /api/admin/users/{id}/role
**Auth:** required, role=admin
**Story:** E1-S3 AC6

Request body:
```json
{ "role": "learner|instructor|admin" }
```

Response `200 OK`:
```json
{ "user_id": "uuid", "role": "string" }
```

Errors: `403 ADMIN_ROLE_REQUIRED`, `404 USER_NOT_FOUND`.

---

### GET /api/admin/courses
**Auth:** required, role=admin
**Story:** app_spec AC-10 ("admin can view all courses across all states")

Query params: `state` (enum, optional filter), `category` (optional), `instructor_id` (optional),
`page`, `limit`.

Response `200 OK`: same item shape as `GET /api/courses`, but `state` is included and all states
are eligible (not just PUBLISHED).

---

### GET /api/admin/analytics
**Auth:** required, role=admin
**Story:** E5-S2 AC3. Response time < 3s for MVP dataset.

Response `200 OK`:
```json
{ "total_enrollments": 120, "total_courses": 15, "total_learners": 80, "total_instructors": 6 }
```

---

### GET /api/admin/analytics/engagement
**Auth:** required, role=admin
**Story:** E5-S2 AC4

Response `200 OK`:
```json
{ "average_progress_percentage": 54, "learner_count_by_band": { "0-25": 10, "25-50": 20, "50-75": 25, "75-100": 25 } }
```

---

## Health

### GET /health
**Auth:** none
**NFR:** NFR-07 — responds within 1s of startup.

Response `200 OK`:
```json
{ "status": "healthy", "version": "0.1.0" }
```
