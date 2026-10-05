# LearnLab — Application Specification

## Overview

LearnLab is a lightweight Learning Management System (LMS) enabling instructors to create and publish courses, learners to enroll and track progress, and administrators to manage the catalog.

See `docs/business-case.md` for domain rules and value proposition.

---

## Functional Acceptance Criteria

### AC-01: Learner Registration & Course Enrollment

**Story:** Learner can register, then enroll in any PUBLISHED course once.

**Acceptance Criteria:**
- Learner can register with email, password, full name
- System prevents duplicate email registrations
- Learner can browse published courses
- Learner can enroll in a PUBLISHED course
- System prevents duplicate enrollment in the same course (one per learner-course pair)
- Learner cannot enroll in DRAFT, UNPUBLISHED, or ARCHIVED courses

**Test Location:** `backend/tests/test_enrollment.py::test_learner_enroll_published_course`

---

### AC-02: Instructor Course Creation

**Story:** Instructor can create courses with metadata; courses start in DRAFT.

**Acceptance Criteria:**
- Instructor can create a course with title, description, category (string), difficulty (BEGINNER|INTERMEDIATE|ADVANCED)
- New courses are in DRAFT state and invisible to learners
- Instructor can view and edit only their own courses
- Course name is required and at least 3 characters

**Test Location:** `backend/tests/test_course_creation.py::test_instructor_create_course`

---

### AC-03: Course Content Authoring

**Story:** Instructor can add modules and nested lessons to a DRAFT course.

**Acceptance Criteria:**
- Instructor can add modules to a DRAFT course with name and order
- Instructor can add lessons to modules with content, order, duration (minutes)
- Instructor can reorder modules and lessons
- Lessons cannot be added to PUBLISHED or UNPUBLISHED courses
- Module and lesson names are required and at least 2 characters

**Test Location:** `backend/tests/test_course_authoring.py::test_instructor_add_module_and_lesson`

---

### AC-04: Course Publication & Visibility

**Story:** Admin can publish DRAFT→PUBLISHED or unpublish PUBLISHED→UNPUBLISHED; learners see only PUBLISHED.

**Acceptance Criteria:**
- Admin can transition DRAFT → PUBLISHED (courses become visible)
- Admin can transition PUBLISHED → UNPUBLISHED (new enrollments blocked)
- Only PUBLISHED courses appear in learner's course discovery
- DRAFT and UNPUBLISHED courses are hidden from learners
- Invalid state transitions raise `InvalidCourseStateException`
- Transition audit trail is logged

**Test Location:** `backend/tests/test_course_publication.py::test_admin_publish_course`

---

### AC-05: Quiz Engine (MCQ & TRUE/FALSE)

**Story:** Quizzes support multiple choice and true/false; auto-graded deterministically.

**Acceptance Criteria:**
- Quiz questions can be MCQ (single correct answer from 4 options) or TRUE/FALSE
- Correct answers are single integers (0–3 for MCQ, 0–1 for TRUE/FALSE)
- Grading returns deterministic integer percentage (0, 25, 50, 75, 100)
- No floating-point calculations
- Quiz metadata: question order, time limit (optional)
- Answers cannot be modified after submission

**Test Location:** `backend/tests/test_quiz_engine.py::test_quiz_grading_deterministic`

---

### AC-06: Multi-Attempt Quizzes

**Story:** Learner can attempt quizzes multiple times; best score recorded; all attempts logged.

**Acceptance Criteria:**
- Learner can attempt the same quiz unlimited times
- Each attempt is timestamped and append-only (immutable)
- Learner score = maximum of all attempts
- Learner can view all attempts with timestamps and scores
- Attempted answers cannot be changed after submit
- Admin can view attempt history per learner per quiz

**Test Location:** `backend/tests/test_quiz_attempts.py::test_learner_multiple_quiz_attempts`

---

### AC-07: Lesson Completion & Progress

**Story:** Learner can mark lessons complete; progress = completed / total.

**Acceptance Criteria:**
- Learner can mark a lesson complete (one-way action; cannot be unmarked)
- Progress % = (completed_lessons / total_lessons) × 100
- Progress is computed per learner per course
- Progress snapshots are retained for historical analysis
- Completion records are immutable and timestamped
- Admin can view learner progress by progress bands (0–25%, 25–50%, 50–75%, 75–100%)

**Test Location:** `backend/tests/test_progress_tracking.py::test_learner_progress_calculation`

---

### AC-08: Course State Machine Enforcement

**Story:** Course lifecycle (DRAFT→PUBLISHED→UNPUBLISHED→ARCHIVED) is validated; invalid transitions fail.

**Acceptance Criteria:**
- Valid transitions: DRAFT→PUBLISHED, PUBLISHED→UNPUBLISHED, UNPUBLISHED→ARCHIVED
- Invalid transitions (e.g., DRAFT→UNPUBLISHED) raise `InvalidCourseStateException`
- State transitions are logged with audit trail (who, when, from, to)
- Published courses cannot be mutated without unpublish transition
- Once ARCHIVED, courses cannot be reactivated

**Test Location:** `backend/tests/test_course_state_machine.py::test_invalid_state_transition`

---

### AC-09: Instructor Progress Aggregation

**Story:** Instructor can view learner progress aggregated by course using progress bands.

**Acceptance Criteria:**
- Instructor can view all learners enrolled in their courses
- For each learner, instructor sees: enrollment date, completion %, quiz scores
- Progress is aggregated by band (0–25%, 25–50%, 50–75%, 75–100%)
- Instructor cannot see learners not enrolled in their courses
- Data is sortable by enrollment date, progress %, score

**Test Location:** `backend/tests/test_instructor_analytics.py::test_instructor_view_learner_progress`

---

### AC-10: Admin Catalog & Enrollment Management

**Story:** Admin can manage course catalog, approve publications, monitor enrollment analytics.

**Acceptance Criteria:**
- Admin can view all courses (DRAFT, PUBLISHED, UNPUBLISHED, ARCHIVED)
- Admin can publish/unpublish courses and manage lifecycle
- Admin can view system-wide enrollment count, completion rates, quiz score distribution
- Admin can search and filter courses by category, status, instructor
- Admin can view learner details: enrollments, completion %, scores
- Admin cannot edit course content (only state transitions)

**Test Location:** `backend/tests/test_admin_console.py::test_admin_view_enrollment_analytics`

---

## Non-Functional Requirements

| NFR | Requirement | Validation |
|-----|-------------|-----------|
| **NFR-01** | Quiz scores deterministic integer % | `test_quiz_engine.py` asserts no float calculations |
| **NFR-02** | Quiz attempts, completions, enrollments append-only | `test_immutability.py` verifies no UPDATE/DELETE on attempt records |
| **NFR-03** | Learner PII never in plaintext logs | `test_pii_logging.py` grep-scans logs for email, phone, performance data |
| **NFR-04** | Auth enforced at controller layer; roles separated | `test_rbac.py` verifies role-based access control; learner cannot access admin endpoints |
| **NFR-05** | Database migrations append-only | `.gitlab-ci.yml` runs migration audit; no rollback migrations allowed |
| **NFR-06** | Structured JSON logs with correlation IDs | `test_structured_logging.py` validates JSON schema and presence of `x-correlation-id` |
| **NFR-07** | Health endpoint responds within 1s of startup | `evaluator` runs `/health` and measures latency |
| **NFR-08** | Architecture rules enforced; instructors cannot grade own course learners; learner cannot access other learner's progress; published courses immutable | `tests/architecture/test_layers.py` enforces dependency boundaries |

---

## Architecture Layers

System follows strict layered architecture (Types → Config → Repository → Service → API → UI):

```
┌─────────────────────────────────────┐
│         Presentation Layer          │
│    Frontend (React + TypeScript)    │
└──────────────────┬──────────────────┘
                   │
┌──────────────────▼──────────────────┐
│      API Layer (FastAPI Routes)     │
│     Type Validation & Auth Check    │
└──────────────────┬──────────────────┘
                   │
┌──────────────────▼──────────────────┐
│     Service Layer (Business Logic)  │
│   Quiz Grading, Progress Tracking   │
│  State Machine Validation, RBAC     │
└──────────────────┬──────────────────┘
                   │
┌──────────────────▼──────────────────┐
│    Repository Layer (Data Access)   │
│   Queries, Append-Only Inserts      │
└──────────────────┬──────────────────┘
                   │
┌──────────────────▼──────────────────┐
│     Config & Types (Shared Domain)  │
│  Enums, Dataclasses, Constants      │
└─────────────────────────────────────┘
```

---

## Next Steps

1. Run `/brd` to expand requirements through Socratic interview
2. Run `/spec` to decompose into story groups and feature registry
3. Run `/design` to create schema designs, mockups, and API contracts
4. Run `/build` or `/implement` to generate code with agent teams
5. Run `/evaluate` to verify sprint contracts and acceptance criteria
