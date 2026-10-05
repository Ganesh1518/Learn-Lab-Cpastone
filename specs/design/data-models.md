# LearnLab — Data Models

All primary keys are UUIDv4 (`uuid4()`), per `.claude/skills/architecture/SKILL.md` — no
auto-increment integer PKs on domain entities. All tables include `created_at`
(`TIMESTAMPTZ NOT NULL DEFAULT now()`); tables that are ever mutated also include `updated_at`.
Append-only tables (`enrollments`, `lesson_completions`, `progress_snapshots`, `quiz_attempts`,
`audit_logs`) have **no** `updated_at` column and no application code path performs `UPDATE` or
`DELETE` against them (enforced by DB trigger — see §11).

`CompletionRecord` (as named in the planning brief) is implemented as the `lesson_completions`
table below — the capstone domain has exactly one kind of completion record (lesson completion),
so a separate generic `completion_records` table would be an unused abstraction.

---

## 1. User

Represents a learner, instructor, or admin account.

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | PK |
| `email` | VARCHAR(255) | NOT NULL, UNIQUE |
| `password_hash` | VARCHAR(255) | NOT NULL (bcrypt hash; never serialized in any API response) |
| `name` | VARCHAR(255) | NOT NULL |
| `role` | ENUM(`learner`, `instructor`, `admin`) | NOT NULL, DEFAULT `learner` |
| `created_at` | TIMESTAMPTZ | NOT NULL |
| `updated_at` | TIMESTAMPTZ | NOT NULL (role can change via admin action — E1-S3 AC6) |

**Indexes:** UNIQUE index on `email` (enforces E1-S1 AC1 at the DB level, not just in service code).

**Relationships:** one `User` (role=instructor) → many `Course.created_by`. One `User`
(role=learner) → many `Enrollment.learner_id`, `QuizAttempt.learner_id`,
`LessonCompletion.learner_id`.

**Example:**
```json
{ "id": "a1b2c3d4-0001-4000-8000-000000000001", "email": "ada@example.com",
  "password_hash": "$2b$12$...", "name": "Ada Lovelace", "role": "instructor",
  "created_at": "2026-09-01T10:00:00Z", "updated_at": "2026-09-01T10:00:00Z" }
```

---

## 2. Course

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | PK |
| `title` | VARCHAR(255) | NOT NULL, `len >= 3` (app-layer validation) |
| `description` | TEXT | NOT NULL |
| `category` | VARCHAR(100) | NOT NULL |
| `difficulty` | ENUM(`beginner`, `intermediate`, `advanced`) | NOT NULL, DEFAULT `beginner` |
| `state` | ENUM(`DRAFT`, `PUBLISHED`, `UNPUBLISHED`, `ARCHIVED`) | NOT NULL, DEFAULT `DRAFT` |
| `created_by` | UUID | NOT NULL, FK → `users.id` |
| `created_at` | TIMESTAMPTZ | NOT NULL |
| `updated_at` | TIMESTAMPTZ | NOT NULL |

**Indexes:** index on `(state)` (catalog filtering, E3-S1); index on `created_by` (instructor's
course list, E2-S1 AC5); composite index on `(category, difficulty)` for catalog filters.

**Relationships:** one `Course` → many `Module.course_id` (cascade-restricted: a module cannot
outlive its course, but courses are never hard-deleted so this is enforced by FK only). One
`Course` → many `Enrollment.course_id`.

**State machine:** `DRAFT → PUBLISHED → UNPUBLISHED → ARCHIVED`, one-way only, enforced in
`CourseStateService` (service layer), not just a DB CHECK constraint, because the valid-transition
rule depends on the *current* row value and must emit an audit log entry atomically.

**Example:**
```json
{ "id": "c1000000-0000-4000-8000-000000000001", "title": "Intro to Python",
  "description": "Learn Python basics.", "category": "programming", "difficulty": "beginner",
  "state": "PUBLISHED", "created_by": "a1b2c3d4-0001-4000-8000-000000000001",
  "created_at": "2026-09-01T10:05:00Z", "updated_at": "2026-09-03T12:00:00Z" }
```

---

## 3. Module

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | PK |
| `course_id` | UUID | NOT NULL, FK → `courses.id` |
| `title` | VARCHAR(255) | NOT NULL, `len >= 2` |
| `order` | INTEGER | NOT NULL |
| `created_at` | TIMESTAMPTZ | NOT NULL |

**Indexes:** composite UNIQUE index on `(course_id, order)` — prevents two modules in the same
course from claiming the same display position. Index on `course_id` for listing.

**Relationships:** one `Module` → many `Lesson.module_id`.

**Example:**
```json
{ "id": "m1000000-0000-4000-8000-000000000001", "course_id": "c1000000-0000-4000-8000-000000000001",
  "title": "Getting Started", "order": 1, "created_at": "2026-09-01T10:10:00Z" }
```

---

## 4. Lesson

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | PK |
| `module_id` | UUID | NOT NULL, FK → `modules.id` |
| `title` | VARCHAR(255) | NOT NULL, `len >= 2` |
| `content` | TEXT | NOT NULL (plain text/markdown, may include URLs) |
| `order` | INTEGER | NOT NULL |
| `created_at` | TIMESTAMPTZ | NOT NULL |

**Indexes:** composite UNIQUE index on `(module_id, order)`. Index on `module_id`.

**Relationships:** one `Lesson` → zero-or-one `Quiz.lesson_id` (quizzes are optional per lesson,
E4-S1). One `Lesson` → many `LessonCompletion.lesson_id`.

**Example:**
```json
{ "id": "l1000000-0000-4000-8000-000000000001", "module_id": "m1000000-0000-4000-8000-000000000001",
  "title": "Installing Python", "content": "See https://python.org/downloads", "order": 1,
  "created_at": "2026-09-01T10:15:00Z" }
```

---

## 5. Quiz

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | PK |
| `lesson_id` | UUID | NOT NULL, UNIQUE, FK → `lessons.id` (one quiz per lesson) |
| `title` | VARCHAR(255) | NOT NULL |
| `created_at` | TIMESTAMPTZ | NOT NULL |

**Indexes:** UNIQUE index on `lesson_id`.

**Relationships:** one `Quiz` → many `Question.quiz_id`. one `Quiz` → many `QuizAttempt.quiz_id`.
`question_count` in API responses is a derived `COUNT(*)` over `questions`, not a stored column
(avoids a second mutable counter that could drift from the real count).

**Example:**
```json
{ "id": "q1000000-0000-4000-8000-000000000001", "lesson_id": "l1000000-0000-4000-8000-000000000001",
  "title": "Python Basics Check", "created_at": "2026-09-01T10:20:00Z" }
```

---

## 6. Question

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | PK |
| `quiz_id` | UUID | NOT NULL, FK → `quizzes.id` |
| `type` | ENUM(`MCQ`, `TRUE_FALSE`) | NOT NULL |
| `text` | TEXT | NOT NULL |
| `options` | JSONB | NULL for `TRUE_FALSE` (implicit `[true, false]`); array of 4 strings for `MCQ` |
| `correct_answer` | VARCHAR(10) | NOT NULL — option letter (`"A"`–`"D"`) for MCQ, `"true"`/`"false"` for TRUE_FALSE, stored as text for a single consistent column type |
| `order` | INTEGER | NOT NULL |
| `created_at` | TIMESTAMPTZ | NOT NULL |

**Indexes:** composite UNIQUE index on `(quiz_id, order)`. Index on `quiz_id`.

**Note:** `correct_answer` is never included in any API response until after the owning learner has
submitted an attempt for that quiz (E4-S1 Notes, E4-S2 AC6) — this is enforced in the service
layer's response serialization, not the schema.

**Example:**
```json
{ "id": "qq100000-0000-4000-8000-000000000001", "quiz_id": "q1000000-0000-4000-8000-000000000001",
  "type": "MCQ", "text": "Which keyword defines a function?",
  "options": ["def", "func", "lambda", "fn"], "correct_answer": "A", "order": 1,
  "created_at": "2026-09-01T10:22:00Z" }
```

---

## 7. Enrollment

Append-only.

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | PK |
| `learner_id` | UUID | NOT NULL, FK → `users.id` |
| `course_id` | UUID | NOT NULL, FK → `courses.id` |
| `enrolled_at` | TIMESTAMPTZ | NOT NULL |

**Indexes:** composite UNIQUE index on `(learner_id, course_id)` — this is the DB-level guarantee
behind E3-S2 AC2/AC6 ("no duplicate enrollments", "concurrent requests handled idempotently via
UNIQUE constraint"). Index on `course_id` (instructor's learner list).

**Relationships:** one `Enrollment` → many `LessonCompletion` (joined via `learner_id` +
course's lessons) → many `ProgressSnapshot.enrollment_id`.

**Example:**
```json
{ "id": "e1000000-0000-4000-8000-000000000001",
  "learner_id": "b1000000-0000-4000-8000-000000000001",
  "course_id": "c1000000-0000-4000-8000-000000000001",
  "enrolled_at": "2026-09-05T09:00:00Z" }
```

---

## 8. QuizAttempt (Attempt)

Append-only.

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | PK |
| `quiz_id` | UUID | NOT NULL, FK → `quizzes.id` |
| `learner_id` | UUID | NOT NULL, FK → `users.id` |
| `answers` | JSONB | NOT NULL — `{question_id: answer}` as submitted |
| `score` | INTEGER | NOT NULL, `0 <= score <= 100` — integer percentage, computed as `round((correct_count / total_questions) * 100)`; no float column anywhere in this table (NFR-01) |
| `submitted_at` | TIMESTAMPTZ | NOT NULL |

**Indexes:** composite index on `(quiz_id, learner_id, score DESC)` — supports the "best score"
query (`MAX(score)` per learner+quiz, E4-S2 AC4) without a table scan.

**Relationships:** many `QuizAttempt` → one `Quiz`, one `User` (learner). "Best score" is a
read-time aggregation, never a separate mutable column.

**Example:**
```json
{ "id": "qa100000-0000-4000-8000-000000000001", "quiz_id": "q1000000-0000-4000-8000-000000000001",
  "learner_id": "b1000000-0000-4000-8000-000000000001",
  "answers": { "qq100000-0000-4000-8000-000000000001": "A" }, "score": 100,
  "submitted_at": "2026-09-05T09:30:00Z" }
```

---

## 9. ProgressSnapshot (Progress)

Append-only. One new row per lesson completion event (not an UPDATE of an existing row) — this
preserves historical progress-over-time while still giving O(1) latest-snapshot reads.

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | PK |
| `enrollment_id` | UUID | NOT NULL, FK → `enrollments.id` |
| `progress_percentage` | INTEGER | NOT NULL, `0 <= progress_percentage <= 100` |
| `completed_lessons` | INTEGER | NOT NULL |
| `total_lessons` | INTEGER | NOT NULL |
| `snapshot_at` | TIMESTAMPTZ | NOT NULL |

**Indexes:** composite index on `(enrollment_id, snapshot_at DESC)` — "latest snapshot per
enrollment" is the hot read path for `GET /api/enrollments/{id}/progress` and for instructor/admin
analytics aggregation (E5-S2).

**Derived field (not stored):** `progress_band` is computed from `progress_percentage` at read
time using the fixed band boundaries below — storing it would risk drift if the banding rule ever
changes, since it's a pure function of a value already in the row:
- `0` → `"0-25"` is actually within band `0-25` (0 inclusive)
- `1–25` → `"0-25"`
- `26–50` → `"25-50"`
- `51–75` → `"50-75"`
- `76–100` → `"75-100"`

**Example:**
```json
{ "id": "ps100000-0000-4000-8000-000000000001",
  "enrollment_id": "e1000000-0000-4000-8000-000000000001",
  "progress_percentage": 30, "completed_lessons": 3, "total_lessons": 10,
  "snapshot_at": "2026-09-06T08:00:00Z" }
```

---

## 10. LessonCompletion (CompletionRecord)

Append-only.

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | PK |
| `learner_id` | UUID | NOT NULL, FK → `users.id` |
| `lesson_id` | UUID | NOT NULL, FK → `lessons.id` |
| `completed_at` | TIMESTAMPTZ | NOT NULL |

**Indexes:** composite UNIQUE index on `(learner_id, lesson_id)` — the DB-level guarantee behind
E5-S1 AC2/AC6 (idempotent completion marking; "UNIQUE(learner_id, lesson_id) at database level").
A second `POST .../complete` call hits this constraint, is caught as an `IntegrityError` by the
repository, and the service returns the existing row with `200 OK` instead of raising.

**Example:**
```json
{ "id": "lc100000-0000-4000-8000-000000000001",
  "learner_id": "b1000000-0000-4000-8000-000000000001",
  "lesson_id": "l1000000-0000-4000-8000-000000000001",
  "completed_at": "2026-09-05T09:10:00Z" }
```

---

## 11. AuditLog

Append-only. Structured JSON format per E5-S3 Notes.

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | PK |
| `correlation_id` | UUID | NOT NULL — propagated from the `x-correlation-id` request header (NFR-06) |
| `entity_type` | ENUM(`user`, `course`, `enrollment`, `quiz_attempt`, `lesson_completion`) | NOT NULL |
| `entity_id` | UUID | NOT NULL |
| `action` | VARCHAR(50) | NOT NULL (e.g. `created`, `published`, `unpublished`, `archived`, `submitted`, `completed`) |
| `actor_id` | UUID | NULL (NULL = system action, e.g. registration) |
| `old_state` | VARCHAR(50) | NULL (used for course state transitions) |
| `new_state` | VARCHAR(50) | NULL |
| `details` | JSONB | NOT NULL, DEFAULT `{}` — non-PII contextual fields only (e.g. `{"score": 70}`) |
| `created_at` | TIMESTAMPTZ | NOT NULL |

**Indexes:** index on `(entity_type, entity_id)`; index on `correlation_id`.

**PII rule (NFR-03, E5-S3 AC6):** `actor_id`, `entity_id`, and any learner reference inside
`details` are always opaque UUIDs — this table never contains `email`, `name`, plaintext
password, or JWT token values. Application-level log scrubbing additionally rejects any `details`
payload containing a key named `email`, `password`, `name`, or `token` before insert.

**Immutability enforcement:** a database trigger (`audit_logs_no_update_delete`) raises on any
`UPDATE`/`DELETE` against this table, independent of application code — satisfies "Hook validates
no UPDATE/DELETE on audit_logs table at commit time" (E5-S3 Notes) as a defense-in-depth backstop
to the repository layer only exposing an `append()` method.

**Example:**
```json
{ "id": "al100000-0000-4000-8000-000000000001",
  "correlation_id": "cr100000-0000-4000-8000-000000000001",
  "entity_type": "course", "entity_id": "c1000000-0000-4000-8000-000000000001",
  "action": "published", "actor_id": "a1b2c3d4-0001-4000-8000-000000000001",
  "old_state": "DRAFT", "new_state": "PUBLISHED", "details": {},
  "created_at": "2026-09-03T12:00:00Z" }
```

---

## 12. Entity-Relationship Summary

```
User (1) ──creates──> (N) Course
Course (1) ──has──> (N) Module
Module (1) ──has──> (N) Lesson
Lesson (0..1) ──has──> (1) Quiz
Quiz (1) ──has──> (N) Question
User[learner] (1) ──enrolls via──> (N) Enrollment ──references──> (1) Course
Enrollment (1) ──produces──> (N) ProgressSnapshot
User[learner] (1) ──completes──> (N) LessonCompletion ──references──> (1) Lesson
User[learner] (1) ──attempts──> (N) QuizAttempt ──references──> (1) Quiz
(all state-changing actions) ──logged to──> AuditLog
```

## 13. Immutability & Append-Only Tables (NFR-02, NFR-05)

`enrollments`, `lesson_completions`, `quiz_attempts`, `progress_snapshots`, `audit_logs` — no
application code path issues `UPDATE`/`DELETE`; each has a DB trigger rejecting those statements
outright. All five tables are populated exclusively through a repository method literally named
`append(...)` (not `save`/`update`) to make the one-way intent visible in code review.
