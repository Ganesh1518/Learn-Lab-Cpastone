# LearnLab — Folder Structure

Backend layering (Types → Config → Repository → Service → API) follows
`.claude/skills/architecture/SKILL.md` and `specs/app_spec.md` §Architecture Layers exactly. Each
layer directory may only import from directories at or below it in this list; `import-linter`
enforces this in CI (see `deployment.md`).

```
LearnLab/
├── backend/
│   ├── src/
│   │   ├── types/                   # Shared domain types — no dependencies on any other layer
│   │   │   ├── __init__.py
│   │   │   ├── enums.py             # Role, CourseState, Difficulty, QuestionType, ProgressBand
│   │   │   ├── ids.py                # UserId, CourseId, ... (UUID newtype aliases)
│   │   │   └── errors.py             # Domain exceptions (InvalidCourseStateException, etc.)
│   │   │
│   │   ├── config/                   # Env loading & validated settings — depends on types/ only
│   │   │   ├── __init__.py
│   │   │   └── settings.py           # DATABASE_URL, JWT_SECRET, JWT_EXPIRES_IN, CORS origins
│   │   │
│   │   ├── repository/                # Data access — depends on types/, config/
│   │   │   ├── __init__.py
│   │   │   ├── db.py                  # SQLAlchemy engine/session factory
│   │   │   ├── models.py              # ORM table definitions (one class per entity in data-models.md)
│   │   │   ├── user_repository.py
│   │   │   ├── course_repository.py
│   │   │   ├── module_repository.py
│   │   │   ├── lesson_repository.py
│   │   │   ├── quiz_repository.py
│   │   │   ├── question_repository.py
│   │   │   ├── enrollment_repository.py       # append() only, no update/delete method exists
│   │   │   ├── quiz_attempt_repository.py     # append() only
│   │   │   ├── progress_snapshot_repository.py # append() only
│   │   │   ├── lesson_completion_repository.py # append() only
│   │   │   └── audit_log_repository.py         # append() only
│   │   │
│   │   ├── service/                   # Business logic — depends on repository/, types/, config/
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py           # register, login, JWT issuance/verification (E1-S1, E1-S2)
│   │   │   ├── authorization_service.py  # RBAC + ownership checks, service-layer re-check (E1-S3)
│   │   │   ├── course_service.py         # course CRUD, module/lesson authoring (E2-S1, E2-S2)
│   │   │   ├── course_state_service.py   # state machine transitions + publish precondition (E2-S3)
│   │   │   ├── catalog_service.py        # search/filter/paginate published courses (E3-S1)
│   │   │   ├── enrollment_service.py     # enroll, dedupe, initial snapshot (E3-S2)
│   │   │   ├── quiz_service.py           # quiz/question authoring, grading (E4-S1, E4-S2)
│   │   │   ├── progress_service.py       # lesson completion, snapshot computation (E5-S1)
│   │   │   ├── analytics_service.py      # band aggregation for instructor/admin (E5-S2)
│   │   │   └── audit_service.py          # PII-scrubbed audit log writer (E5-S3)
│   │   │
│   │   ├── api/                        # Routing & serialization — depends on service/, types/
│   │   │   ├── __init__.py
│   │   │   ├── main.py                 # FastAPI app factory, middleware registration
│   │   │   ├── deps.py                 # JWT auth dependency, get_current_user()
│   │   │   ├── middleware/
│   │   │   │   ├── correlation_id.py   # x-correlation-id generation/propagation (NFR-06)
│   │   │   │   └── logging.py          # structured JSON request logging
│   │   │   ├── schemas/                # Pydantic request/response DTOs, one file per domain area
│   │   │   │   ├── auth_schemas.py
│   │   │   │   ├── course_schemas.py
│   │   │   │   ├── quiz_schemas.py
│   │   │   │   ├── enrollment_schemas.py
│   │   │   │   └── analytics_schemas.py
│   │   │   └── routers/
│   │   │       ├── auth_router.py          # POST /auth/register, /auth/login
│   │   │       ├── courses_router.py       # /courses CRUD, /courses/{id}/state
│   │   │       ├── modules_router.py       # /courses/{id}/modules
│   │   │       ├── lessons_router.py       # /courses/{id}/modules/{id}/lessons
│   │   │       ├── quizzes_router.py       # /courses/.../quiz, /quizzes/{id}/questions, /attempts
│   │   │       ├── enrollments_router.py   # /enrollments, /enrollments/{id}/progress, .../complete
│   │   │       ├── learners_router.py      # /learners/{id}/progress
│   │   │       ├── admin_router.py         # /admin/users, /admin/courses, /admin/analytics*
│   │   │       └── health_router.py        # /health
│   │   │
│   │   └── main.py                      # uvicorn entrypoint
│   │
│   ├── migrations/                      # Alembic — forward-only migration files (NFR-05)
│   │   ├── versions/
│   │   └── env.py
│   │
│   ├── tests/
│   │   ├── unit/                        # service-layer logic, mocked repositories
│   │   │   ├── test_auth_service.py
│   │   │   ├── test_authorization_service.py
│   │   │   ├── test_course_state_service.py
│   │   │   ├── test_quiz_service.py
│   │   │   ├── test_progress_service.py
│   │   │   └── test_analytics_service.py
│   │   ├── integration/                 # real test DB, full repository+service path
│   │   │   ├── test_enrollment.py              # AC-01
│   │   │   ├── test_course_creation.py         # AC-02
│   │   │   ├── test_course_authoring.py        # AC-03
│   │   │   ├── test_course_publication.py      # AC-04
│   │   │   ├── test_quiz_engine.py             # AC-05
│   │   │   ├── test_quiz_attempts.py           # AC-06
│   │   │   ├── test_progress_tracking.py       # AC-07
│   │   │   ├── test_course_state_machine.py    # AC-08
│   │   │   ├── test_instructor_analytics.py    # AC-09
│   │   │   ├── test_admin_console.py           # AC-10
│   │   │   ├── test_immutability.py            # NFR-02
│   │   │   ├── test_pii_logging.py             # NFR-03
│   │   │   ├── test_rbac.py                    # NFR-04
│   │   │   └── test_structured_logging.py      # NFR-06
│   │   └── architecture/                # import-linter / layering tests
│   │       ├── test_layers.py                  # NFR-08, no upward imports
│   │       ├── test_no_mutable_audit_access.py
│   │       └── test_ownership_boundaries.py
│   │
│   ├── alembic.ini
│   ├── pyproject.toml
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── types/                     # Shared TS interfaces mirroring backend DTOs
│   │   │   ├── course.ts
│   │   │   ├── quiz.ts
│   │   │   ├── enrollment.ts
│   │   │   └── user.ts
│   │   ├── config/                    # env, API base URL, feature flags
│   │   │   └── env.ts
│   │   ├── api/                       # typed fetch client, one module per resource
│   │   │   ├── client.ts              # fetch wrapper, attaches JWT, correlation id
│   │   │   ├── authApi.ts
│   │   │   ├── coursesApi.ts
│   │   │   ├── quizzesApi.ts
│   │   │   └── enrollmentsApi.ts
│   │   ├── hooks/                     # data-fetching/state hooks built on api/
│   │   │   ├── useAuth.ts
│   │   │   ├── useCourseCatalog.ts
│   │   │   ├── useEnrollment.ts
│   │   │   └── useQuizAttempt.ts
│   │   ├── components/                # reusable UI primitives
│   │   │   ├── CourseCard.tsx
│   │   │   ├── ProgressBar.tsx
│   │   │   ├── QuizQuestion.tsx
│   │   │   └── RoleGuard.tsx
│   │   └── app/                       # pages, layouts, routing
│   │       ├── learner/
│   │       │   ├── CatalogPage.tsx
│   │       │   ├── CourseDetailPage.tsx
│   │       │   ├── QuizPage.tsx
│   │       │   └── ProgressDashboardPage.tsx
│   │       ├── instructor/
│   │       │   ├── CourseEditorPage.tsx
│   │       │   ├── QuizEditorPage.tsx
│   │       │   └── AnalyticsPage.tsx
│   │       ├── admin/
│   │       │   ├── CatalogManagementPage.tsx
│   │       │   └── AdminAnalyticsPage.tsx
│   │       └── router.tsx
│   ├── tests/
│   │   ├── unit/
│   │   └── e2e/                        # Playwright specs, mirrors e2e/ at repo root
│   ├── vite.config.ts
│   ├── package.json
│   └── .env.example
│
├── e2e/                                 # repo-root Playwright config + MCP-driven specs (existing dir)
│
├── specs/                               # existing — BRD, stories, design (this directory)
├── docs/                                # existing — business-case, architecture, tdd, evidence
├── sprint-contracts/                    # existing — harness sprint contracts
└── .claude/                             # existing — harness substrate (agents, skills, commands, hooks)
```

## Notes

- **Types and Config have zero outbound dependencies on application logic** — they are pure
  domain vocabulary, matching the architecture skill's "no dependencies" rule for `types/`.
- **No `api/` → `repository/` imports anywhere.** Routers call services only; this is the rule
  `tests/architecture/test_layers.py` enforces for NFR-08.
- **Append-only repositories expose `append()`, never `update()`/`delete()`** — this is a naming
  convention enforced by code review and `test_no_mutable_audit_access.py`, not just a comment.
- Frontend `api/` plays the same role as backend `repository/` — it is the only place that knows
  the HTTP contract; `hooks/` and `components/` never call `fetch` directly.
