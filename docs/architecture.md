# LearnLab — Architecture Reference

## System Architecture

LearnLab follows a client-server architecture with strict layered backend design.

```
┌────────────────────────────────────────────────────────────┐
│                    Frontend (React + Vite)                 │
│  - Course Discovery & Enrollment                           │
│  - Learner Dashboard (Progress, Quiz Attempts)             │
│  - Instructor Workbench (Course Authoring)                 │
│  - Admin Console (Catalog, Analytics)                      │
└────────────────┬─────────────────────────────────────────┘
                 │ HTTPS
┌────────────────▼─────────────────────────────────────────┐
│           API Server (FastAPI + Python 3.12)              │
│  ┌──────────────────────────────────────────────────────┐ │
│  │ REST Endpoints (courses, enrollments, quizzes, etc.) │ │
│  │ Authentication (JWT, Role-based Access Control)      │ │
│  └──────────────────────────────────────────────────────┘ │
└────────────────┬─────────────────────────────────────────┘
                 │
┌────────────────▼─────────────────────────────────────────┐
│          Service Layer (Business Logic)                    │
│  ┌──────────────────────────────────────────────────────┐ │
│  │ QuizGradingService (deterministic scoring)           │ │
│  │ ProgressTrackingService (completion %, snapshots)    │ │
│  │ CourseStateService (state machine validation)        │ │
│  │ EnrollmentService (deduplication, role checks)       │ │
│  │ AuthorizationService (RBAC enforcement)              │ │
│  └──────────────────────────────────────────────────────┘ │
└────────────────┬─────────────────────────────────────────┘
                 │
┌────────────────▼─────────────────────────────────────────┐
│           Repository Layer (Data Access)                   │
│  ┌──────────────────────────────────────────────────────┐ │
│  │ CourseRepository (append-only, immutable)            │ │
│  │ EnrollmentRepository (audit trail)                   │ │
│  │ QuizAttemptRepository (append-only history)          │ │
│  │ LessonCompletionRepository (immutable timestamps)    │ │
│  │ ProgressSnapshotRepository (historical data)         │ │
│  └──────────────────────────────────────────────────────┘ │
└────────────────┬─────────────────────────────────────────┘
                 │
┌────────────────▼─────────────────────────────────────────┐
│          Database (SQLite + Migrations)                    │
│  - All writes are INSERTs (no UPDATEs to audit tables)    │
│  - Migrations are append-only (.sql files)                │
│  - Foreign keys enforce referential integrity             │
│  - Indexes on frequently-queried columns                  │
└──────────────────────────────────────────────────────────┘
```

## Karpathy Ratchet Loop

LearnLab uses the Harness Engine's Generator → Evaluator → ratchet workflow:

```
        ┌──────────────────────────────────┐
        │     Feature Story (AC-NN)         │
        └──────────────────┬────────────────┘
                           │
        ┌──────────────────▼────────────────┐
        │      Generator Agent              │
        │  - Writes failing test            │
        │  - Implements feature             │
        │  - Commits to feature branch      │
        └──────────────────┬────────────────┘
                           │
        ┌──────────────────▼────────────────┐
        │     Evaluator Agent               │◄──────────┐
        │  - Runs test suite (pytest)       │           │
        │  - Runs architecture tests        │           │
        │  - Runs Playwright E2E            │           │
        │  - Verifies sprint contract       │           │
        └──────────────────┬────────────────┘           │
                           │                            │
                 score ≥ threshold?                     │
                      /          \                      │
                    Yes            No                   │
                     │              │                   │
            ┌────────▼──┐  ┌───────▼─────────┐         │
            │  PR Ready │  │  Design Critic  │         │
            │  (merge)  │  │  suggests fix   │         │
            └───────────┘  └───────┬─────────┘         │
                                   │                    │
                           ┌───────▼─────────┐         │
                           │  Generator      │─────────┘
                           │  applies fix    │  (max 5 iterations)
                           └─────────────────┘
```

## Layered Architecture & Dependencies

One-way dependency enforcement (enforced by `import-linter`):

```
Domain Types
    ▲
    │ (uses)
    │
Config / Constants
    ▲
    │ (uses)
    │
Repositories (SQLite queries, append-only)
    ▲
    │ (uses)
    │
Services (business logic, RBAC, state machine)
    ▲
    │ (uses)
    │
API Routes (FastAPI endpoints, DTO validation)
    ▲
    │ (calls)
    │
Frontend UI (React components)
```

**Constraint:** No circular imports. No cross-layer skips (e.g., API cannot directly query DB).

## Key Design Decisions

### 1. Append-Only Quiz Attempts
- Each quiz attempt is an INSERT into `quiz_attempts` table
- Scores are never UPDATEd; learner score = MAX(scores)
- Provides immutable audit trail for grading disputes

### 2. Deterministic Grading (No Floats)
- Quiz percentages: 0, 25, 50, 75, 100
- Calculation: `(correct_count / total_questions) * 100` → integer via `int()`
- Prevents floating-point precision errors

### 3. Course State Machine
- Valid transitions only: DRAFT → PUBLISHED → UNPUBLISHED → ARCHIVED
- Enforced in `CourseStateService.transition_state()`
- Raises `InvalidCourseStateException` on invalid transitions

### 4. Role-Based Access Control (RBAC)
- Three roles: LEARNER, INSTRUCTOR, ADMIN
- Enforced at API controller layer via `@require_role("INSTRUCTOR")`
- Database queries filter by `user_id` and role

### 5. Progress Snapshots
- Computed on-demand but cached (learner can call `/progress` frequently)
- Snapshot table stores historical progress per learner per course
- Enables rollup reports without recalculating history

## Testing Strategy

### Unit Tests (pytest)
- Test each service in isolation (mocked dependencies)
- Cover business logic: quiz grading, progress calculation, state transitions
- Target: ≥ 20 unit tests covering all AC

### Architecture Tests (import-linter)
- Enforce dependency layering
- Verify RBAC boundaries (instructors cannot grade own course)
- Validate immutability of attempt records

### E2E Tests (Playwright)
- Test full user journeys: enroll → complete lesson → attempt quiz
- Validate UI state reflects backend data
- Test learner/instructor/admin workflows
- Target: ≥ 5 critical user journeys

### Coverage
- Minimum 80% code coverage
- Report generated after each test run
- Regression detected if coverage drops below 80%

## Deployment

### Local Development
```bash
cd backend && uv run uvicorn src.main:app --reload
cd frontend && npm run dev
```

### Docker (future)
```bash
docker compose up --build
```

### Health Check
```bash
curl http://localhost:8000/health
# { "status": "healthy", "version": "0.1.0" }
```

---

See `.claude/architecture.md` for the Harness Engine's full design reference and hook execution order.
