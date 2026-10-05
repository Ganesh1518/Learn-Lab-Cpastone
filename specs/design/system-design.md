# LearnLab — System Design

## 1. Purpose and Scope

This document defines the system architecture for LearnLab (BC-AINE-011), a lightweight LMS
supporting learner enrollment/progress tracking, instructor course authoring, and admin catalog
governance. It covers component topology, data flow, and the rationale behind each major
technology decision. It is derived from `specs/app_spec.md`, `docs/business-case.md`, all files
under `specs/stories/`, and `specs/stories/dependency-graph.md`.

Scope is bounded by the capstone's explicit non-goals: no video streaming/CDN, no payments, no
live classes, no proctoring, no certification, no SSO. Designing infrastructure for any of these
would be speculative over-engineering for a 20-hour, single-learner engagement — so it is excluded.

## 2. Alternatives Considered

### 2.1 Monolith vs. Microservices

| Option | Trade-off |
|---|---|
| **Monolith (chosen)** | Single FastAPI service, single SQLite/Postgres-compatible database. One deployable unit, one test suite, one CI pipeline. |
| Microservices (auth svc, course svc, quiz svc, progress svc) | Would isolate failure domains and allow independent scaling, but introduces network calls for every cross-domain operation (e.g., quiz submission needs enrollment status from "enrollment service", which needs course state from "course service"). Adds distributed-transaction complexity to satisfy append-only/immutability NFRs across service boundaries. |

**Decision:** Monolith. The domain is a single bounded context — courses, modules, lessons,
quizzes, enrollments, and progress are all tightly coupled through foreign keys and shared
transactional invariants (e.g., "enrollment must exist before lesson completion", "course must be
PUBLISHED before enrollment"). Enforcing these invariants is a single ACID transaction in a
monolith and a distributed saga in a microservices split. At this scale (100–500 learners per
NFR-05 of `specs/stories/E5-S2.md`), microservices add operational overhead with no scaling
benefit. Layering discipline (Types → Config → Repository → Service → API) gives most of the
modularity benefit of service boundaries without the network cost, and matches the layered
architecture mandated in `specs/app_spec.md` and `.claude/skills/architecture/SKILL.md`.

### 2.2 SQL vs. NoSQL

| Option | Trade-off |
|---|---|
| **Relational (chosen): SQLite for dev/CI, Postgres-compatible via SQLAlchemy for prod** | Strong referential integrity, UNIQUE constraints, and transactional guarantees map directly onto domain rules: one enrollment per (learner, course), one completion per (learner, lesson), append-only audit/attempt tables. |
| NoSQL (document store, e.g., MongoDB) | Would require re-implementing uniqueness and foreign-key constraints in application code, which is exactly the kind of invariant this domain needs the database to guarantee (NFR-02, NFR-05). Course → Module → Lesson → Quiz → Question is a deep, strictly-ordered hierarchy better served by joins than embedded documents, since lessons and quizzes are queried independently of their parent course. |

**Decision:** Relational database via SQLAlchemy ORM + Alembic migrations. SQLite is used for
local dev and CI (zero infra, fast test runs); the ORM layer is Postgres-compatible so a
production deployment can swap `DATABASE_URL` without code changes (see `deployment.md`).
UNIQUE constraints enforce `(learner_id, course_id)` on enrollments and `(learner_id, lesson_id)`
on lesson completions at the database level, not just in service code — satisfying
`specs/stories/E3-S2.md` AC2 and `specs/stories/E5-S1.md` AC2 even under concurrent requests.

### 2.3 Synchronous vs. Asynchronous Processing

| Option | Trade-off |
|---|---|
| **Synchronous request/response (chosen)** | Every write (enrollment, completion, quiz attempt) computes and persists its resulting state (progress snapshot, score) within the same request/transaction. |
| Async via message queue (e.g., progress recomputation on a worker) | Would decouple write latency from snapshot computation, but introduces eventual consistency — a learner marking a lesson complete would not see updated progress until a worker runs. `specs/stories/E5-S1.md` AC5 explicitly requires snapshots to be "pre-computed" at write time with "no on-demand calculation required for reads," which an async worker would violate unless the API blocked on worker completion anyway (negating the benefit). |

**Decision:** Synchronous. FastAPI's `async def` route handlers are used for I/O concurrency
(non-blocking DB calls under load), but there is no message broker, no background job runner, and
no eventual-consistency window. Progress percentage and quiz score are computed in the same
service-layer transaction that records the triggering event. This is the simplest design that
satisfies the immediacy requirements in E4-S2 AC5 ("score visible immediately") and E5-S1 AC5.

### 2.4 Authentication

**Decision:** Stateless JWT (HS256), per `specs/stories/E1-S2.md`. No server-side session store is
needed because the MVP has no requirement for forced logout/session revocation. Token carries
`user_id`, `email`, `role` claims and a 24-hour `exp`. Secret loaded from `JWT_SECRET` env var
(never committed — see `deployment.md` §Secrets Management).

## 3. Component Topology

```
┌───────────────────────────────────────────────────────────┐
│                  Frontend — React 18 + Vite + TS            │
│  Learner Dashboard | Instructor Workbench | Admin Console   │
└───────────────────────────┬───────────────────────────────┘
                            │ HTTPS / JSON (fetch)
┌───────────────────────────▼───────────────────────────────┐
│               API Layer — FastAPI (Python 3.12)              │
│  Pydantic request/response models · JWT auth middleware     │
│  Routers: auth, courses, modules, lessons, quizzes,          │
│           enrollments, progress, analytics, admin            │
└───────────────────────────┬───────────────────────────────┘
                            │ calls (one-way, never reversed)
┌───────────────────────────▼───────────────────────────────┐
│                  Service Layer (business logic)              │
│  AuthService · AuthorizationService (RBAC) ·                 │
│  CourseService · CourseStateService ·                        │
│  QuizService (grading) · EnrollmentService ·                 │
│  ProgressService · AnalyticsService · AuditService           │
└───────────────────────────┬───────────────────────────────┘
                            │ calls
┌───────────────────────────▼───────────────────────────────┐
│               Repository Layer (data access)                 │
│  UserRepo · CourseRepo · ModuleRepo · LessonRepo ·            │
│  QuizRepo · QuestionRepo · EnrollmentRepo ·                   │
│  AttemptRepo (append-only) · ProgressSnapshotRepo             │
│  (append-only) · LessonCompletionRepo (append-only) ·         │
│  AuditLogRepo (append-only)                                   │
└───────────────────────────┬───────────────────────────────┘
                            │ SQL (SQLAlchemy Core/ORM)
┌───────────────────────────▼───────────────────────────────┐
│         Database — SQLite (dev/CI) / Postgres (prod)          │
│  Alembic migrations · FK constraints · UNIQUE constraints     │
│  No UPDATE/DELETE triggers on audit_logs, quiz_attempts,       │
│  lesson_completions, progress_snapshots, enrollments           │
└───────────────────────────────────────────────────────────┘
```

Types and Config are cross-cutting (used by every layer above them, per
`.claude/skills/architecture/SKILL.md`) and are omitted from the diagram for clarity; see
`folder-structure.md` for their placement.

## 4. Key Data Flows

### 4.1 Course Publication (E2-S3)
1. Instructor calls `PATCH /api/courses/{id}/state {state: PUBLISHED}`.
2. API layer verifies JWT, extracts `user_id`.
3. `CourseStateService.transition(course_id, target_state, actor)`:
   - Loads course via `CourseRepo`.
   - Verifies `course.created_by == actor.user_id` (ownership) via `AuthorizationService`.
   - Verifies current state is `DRAFT` (only valid predecessor for `PUBLISHED`).
   - Verifies course has ≥1 module with ≥1 lesson (publication precondition, E2-S3 Notes).
   - Updates `course.state`, `course.updated_at`.
   - Writes `AuditLogRepo.append(entity_type=course, action=published, old_state=DRAFT, new_state=PUBLISHED, actor_id, correlation_id)`.
   - All of the above in one DB transaction.
4. Returns `200 OK` with updated course state.

### 4.2 Quiz Submission and Grading (E4-S2)
1. Learner calls `POST /api/quizzes/{quiz_id}/attempts {answers: {...}}`.
2. `AuthorizationService` confirms learner has an active `Enrollment` in the quiz's course.
3. `QuizService.grade_and_record(quiz_id, learner_id, answers)`:
   - Loads questions + correct answers via `QuestionRepo`.
   - Computes `score = round((correct_count / total_questions) * 100)` — integer division per
     NFR-01, no floats persisted.
   - Inserts a new `QuizAttempt` row (append-only; never updates a prior attempt).
   - Writes audit log entry with masked `learner_id`.
4. Returns `201 Created` with `attempt_id`, `score`, `submitted_at`. Correct answers are included
   in the response per E4-S2 AC6 (revealed only after submission).
5. "Best score" (E4-S2 AC4) is a read-time `MAX(score)` aggregation over `QuizAttempt` rows for
   that learner+quiz, not a separately maintained column — avoids a second mutable write path.

### 4.3 Lesson Completion and Progress Snapshot (E5-S1)
1. Learner calls `POST /api/enrollments/{enrollment_id}/lessons/{lesson_id}/complete`.
2. `AuthorizationService` confirms `enrollment.learner_id == actor.user_id`.
3. `ProgressService.mark_complete(enrollment_id, lesson_id)`:
   - Attempts `LessonCompletionRepo.insert(learner_id, lesson_id, completed_at)`; a UNIQUE
     constraint on `(learner_id, lesson_id)` makes a duplicate call a no-op caught as an
     IntegrityError and converted to "already completed" (idempotent 200, not 201 — E5-S1 AC2).
   - Recomputes `completed_lessons / total_lessons` for the course and inserts a new
     `ProgressSnapshot` row (append-only history, not an update) in the same transaction.
   - Writes audit log entry (masked learner id).
4. Returns `201 Created` (or `200 OK` on idempotent repeat) with the new snapshot summary.

### 4.4 Authorization (defense in depth, E1-S3)
Every authenticated request passes through two independent checks:
- **API layer:** JWT signature + expiry verified by middleware before the route handler runs;
  missing/invalid token → `401`. Role claim read from the verified token only — a `role` field in
  the request body or headers is never trusted.
- **Service layer:** Each service method re-checks role and resource ownership against the actor
  passed in (not re-trusting that the API layer already filtered), e.g.
  `CourseService.get_analytics(course_id, actor)` independently verifies
  `course.created_by == actor.user_id or actor.role == ADMIN`. This defends against future routes
  that call a service method without going through the intended controller.

## 5. Technology Stack Summary

| Concern | Choice | Rationale |
|---|---|---|
| Backend language/framework | Python 3.12, FastAPI | Matches existing `docs/architecture.md`; async-capable, Pydantic gives request/response typing for free. |
| ORM / migrations | SQLAlchemy 2.x + Alembic | Append-only migration discipline (NFR-05); Postgres-compatible for prod. |
| Database | SQLite (dev/CI) → Postgres (prod) | Zero-infra local dev; same SQL dialect subset works on both via SQLAlchemy. |
| Auth | JWT (HS256), bcrypt password hashing | Stateless, matches E1-S1/E1-S2 requirements exactly. |
| Frontend | React 18 + TypeScript + Vite | Matches existing `docs/architecture.md`; fast dev server, typed API client. |
| Styling | Tailwind CSS | Rapid, consistent UI for three distinct role-based views. |
| Logging | Structured JSON via `structlog` or stdlib `logging` + JSON formatter, correlation ID middleware | NFR-06. |
| Testing | pytest (backend unit/integration), Playwright (E2E), import-linter (architecture tests) | Matches rubric requirements in `learnlab-capstone-requirements.md`. |
| CI/CD | GitHub Actions | See `deployment.md`. |

## 6. Resolved Spec Ambiguities

The following conflicts between `specs/app_spec.md` (BRD-level) and `specs/stories/*.md`
(later, more granular) were found. Per CLAUDE.md's spec-is-truth rule, the story files are treated
as authoritative since they are the more recent, decomposed artifact:

1. **Who publishes a course?** `app_spec.md` AC-04 says "Admin can publish DRAFT→PUBLISHED or
   unpublish PUBLISHED→UNPUBLISHED." `specs/stories/E2-S3.md` says "Instructors can publish DRAFT
   courses... Admins can unpublish PUBLISHED courses and archive UNPUBLISHED courses."
   **Resolution:** Instructors publish their own DRAFT courses; Admins unpublish and archive. This
   is reflected in `api-contracts.md` and enforced in `CourseStateService`.
2. **Lesson-completion audit endpoint path.** `specs/stories/E5-S3.md` Notes reference
   `POST /api/lessons/{id}/complete`, while `specs/stories/E5-S1.md` (the authoritative AC source
   for this feature) defines `POST /api/enrollments/{enrollment_id}/lessons/{lesson_id}/complete`.
   **Resolution:** The E5-S1 path is canonical; the audit log is written as a side effect of that
   endpoint.
3. **Learner cross-check endpoint.** `specs/stories/E1-S3.md` AC1 references
   `GET /api/learners/{other_learner_id}/progress` to illustrate an RBAC violation, but no story
   formally specifies this endpoint's success shape. **Resolution:** added as
   `GET /api/learners/{learner_id}/progress`, returning the learner's progress across all of their
   enrollments — this is the natural backing endpoint for the learner dashboard's "progress across
   enrolled courses" requirement in `learnlab-capstone-requirements.md`. Documented fully in
   `api-contracts.md`.

## 7. Non-Functional Requirement Mapping

| NFR | Design mechanism |
|---|---|
| NFR-01 (deterministic integer grading) | `QuizService` uses integer arithmetic only: `(correct * 100) // total` with explicit rounding rule documented in `api-contracts.md`; no `float` type touches persisted score. |
| NFR-02 (append-only) | `quiz_attempts`, `lesson_completions`, `enrollments`, `progress_snapshots`, `audit_logs` tables have no application code path that issues UPDATE/DELETE; enforced further by a DB-level trigger (see `data-models.md`) and a pre-commit hook. |
| NFR-03 (no PII in logs) | `AuditService` stores only `user_id` (UUID) and hashed/masked identifiers, never email/name; structured logger scrubs known PII field names. |
| NFR-04 (auth boundary) | JWT verification in API middleware + independent re-check in every service method (§4.4). |
| NFR-05 (append-only migrations) | Alembic migrations are forward-only; no `downgrade()` bodies beyond `pass`. |
| NFR-06 (structured JSON logs + correlation ID) | Middleware generates/propagates `x-correlation-id`; all log lines are JSON with that field. |
| NFR-07 (health endpoint <1s) | `GET /health` has no DB dependency beyond a lightweight `SELECT 1`; returns immediately after app startup. |
| NFR-08 (layering/ownership rules as tests) | import-linter contract in CI enforces Types→Config→Repository→Service→API→UI; ownership checks unit-tested in `tests/unit/test_authorization_service.py`. |

## 8. Open Assumptions

- No email verification or password reset flow (explicitly out of scope per E1-S1 Notes).
- Course browsing (`GET /api/courses`) is public/unauthenticated per E3-S1 AC1; all other endpoints
  require a valid JWT.
- Rate limiting on `/api/auth/login` (E1-S2 Notes) is implemented as a simple in-memory sliding
  window per IP+email for MVP; a distributed rate limiter (Redis) is out of scope at this scale.
