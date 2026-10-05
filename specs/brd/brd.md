# LearnLab — Business Requirements Document

**Project:** LearnLab (Lightweight Learning Management System)  
**Business Case:** BC-AINE-011 (AI-Native Engineer Capstone)  
**Document Date:** 2026-10-05  
**Status:** Approved for implementation  

---

## Executive Summary

LearnLab is a lightweight, AI-native Learning Management System designed for individual instructors and small academic departments that need a simple, auditable platform to create courses, enroll learners, and track progress without the complexity and cost of heavyweight LMS platforms.

**Core value proposition:**
- Instructors author and publish courses with minimal overhead (5-module course in <30 minutes)
- Learners enroll, learn at their own pace, and receive transparent progress tracking
- Admins manage the course catalog and view system-wide analytics
- All learner actions (enrollments, quiz attempts, lesson completions) are immutable and append-only for regulatory compliance and auditability

**MVP scope:** Course authoring, learner enrollment, progress tracking, deterministic quiz grading, role-based access control, and append-only audit trails.

---

## Problem Statement

Educational institutions and independent instructors face a choice between:

1. **Heavyweight LMS platforms** (Moodle, Canvas, Blackboard) — expensive, feature-heavy, require significant configuration overhead
2. **Disconnected tools** (spreadsheets, Google Forms, manual tracking) — fragmented data, no integrated workflow, weak auditability, manual grading, risk of data loss

The result is:
- Higher setup and operational effort
- Fragmented learner/enrollment/progress data across multiple systems
- Manual, error-prone progress tracking and quiz grading
- Inconsistent scoring logic
- Weak audit trails and compliance record-keeping
- Greater risk of accidental modification or loss of historical records

**LearnLab solves this** by providing a lightweight, focused platform with:
- Simple course authoring without configuration overhead
- Transparent learner progress tracking with deterministic grading
- Auditable, append-only records for regulatory compliance
- Clear role boundaries (learner/instructor/admin) enforced at all layers
- Clean, usable UI that requires minimal training

---

## Target Users

### 1. Instructors
**Who:** Educators who want to create and publish structured online courses  
**Context:** Working independently or within small departments  
**Pain points:** Configuration overhead, complex authoring tools, time spent on tech rather than content  
**Needs:** Quick course setup, module/lesson organization, quiz support, learner progress visibility  

### 2. Learners
**Who:** Students seeking self-paced online learning with transparent progress tracking  
**Context:** Enrolled in courses, accessing lessons and quizzes across different courses  
**Pain points:** Fragmented learning tools, unclear progress, manual tracking  
**Needs:** Simple course browsing, enrollment, progress visibility, quiz attempt tracking, fair grading  

### 3. Admins
**Who:** Curriculum managers and institutional administrators  
**Context:** Overseeing course catalog, approving publications, monitoring learner engagement  
**Pain points:** Lack of visibility into enrollment and completion, manual approval workflows  
**Needs:** Course lifecycle management, publication approval, system-level enrollment analytics, learner progress aggregation  

---

## Success Metrics (90-Day MVP Targets)

### Quantitative Metrics
- **10+ instructors** create and publish courses
- **100+ learner enrollments** across all courses
- **60%+ learner activation rate** (active engagement within 7 days of enrollment)
- **50%+ course completion rate** among activated learners
- **100% valid course lifecycle transitions** enforced (no invalid state changes)
- **100% deterministic quiz scoring** for all supported question types
- **100% append-only/audit requirements** preserved (no unauthorized modifications)

### Qualitative Metrics
- Instructors report ability to create 5-module course in <30 minutes
- Learners report clear progress visibility
- All acceptance criteria (AC-01 through AC-10) pass with 100% test coverage
- System operates reliably under MVP load conditions

---

## Scope

### In Scope (MVP)

**Core Features:**
1. **User Management**
   - Registration and login (email + password)
   - Role assignment (learner, instructor, admin)
   - User profile (minimal: name, email, role)

2. **Course Authoring** (Instructor)
   - Create courses with title, description, category, difficulty
   - Organize courses into modules and lessons
   - Compose lesson content (plain/rich text, external media links)
   - Add quizzes to lessons

3. **Quiz Management** (Instructor)
   - Create quizzes with MCQ and TRUE/FALSE questions
   - Configure correct answers
   - Deterministic integer scoring
   - Cannot publish course with empty quiz or quiz with zero questions

4. **Course Lifecycle** (Admin/Instructor)
   - State machine: DRAFT → PUBLISHED → UNPUBLISHED → ARCHIVED
   - Only PUBLISHED courses visible to learners
   - Only DRAFT courses editable by instructors
   - Valid transitions enforced; invalid transitions rejected with 409 Conflict

5. **Learner Enrollment**
   - Browse PUBLISHED courses by category, difficulty, title search
   - Enroll in PUBLISHED courses
   - One enrollment per learner-course pair (deduplication enforced)
   - Enrollment allowed only for PUBLISHED courses

6. **Learning & Progress**
   - Learner views enrolled courses and current progress
   - Mark lessons complete (idempotent operation)
   - Progress = (completed_lessons / total_lessons) × 100%
   - Progress bands: 0–25%, 25–50%, 50–75%, 75–100%
   - Pre-computed progress snapshots for efficient reads

7. **Quiz Attempts**
   - Attempt quiz multiple times
   - Best score retained
   - All attempts immutable and append-only
   - Deterministic integer percentage grading
   - Score visible immediately after submission
   - Correct answers revealed only after submission (not before)

8. **Analytics** (Admin/Instructor)
   - Instructor views learner progress by progress band for their courses
   - Admin views system-level enrollment counts and engagement analytics
   - No predictive/AI-based at-risk detection in MVP
   - Lightweight, deterministic aggregation only

9. **Access Control**
   - Learner can view/modify only own learner-specific data
   - Instructor can view/modify only their own courses and enrolled learners
   - Admin access to system-level data
   - RBAC enforced at API controller AND service layer
   - No single-channel authorization (no API-key-only, no client-supplied roles)

10. **Append-Only Audit Trail**
    - Quiz attempts: INSERT-only (no UPDATE)
    - Lesson completions: INSERT-only (no UPDATE)
    - Enrollments: INSERT-only (no UPDATE)
    - Course state changes: recorded as new state records or explicit audit rows
    - PII never logged in plaintext
    - Structured JSON logs with correlation IDs
    - Audit logs immutable and append-only

---

### Out of Scope (Future Enhancements)

- **Notifications & Communication:** No email, push, SMS, or in-app messaging on publication or enrollment
- **Discussion & Collaboration:** No forums, chat, direct messaging, or Q&A
- **Question Banks:** No reusable question pools or cross-course question libraries
- **Advanced Content:** No native video hosting, SCORM, xAPI, multimedia pipelines
- **Data Export:** No CSV, Excel, or PDF export for instructors/admins
- **External Integrations:** No LTI, Canvas, Blackboard, Moodle, LDAP, Okta, Google Workspace, SSO, SAML
- **Proctoring & Anti-Cheat:** No exam monitoring or anti-cheating measures
- **Certifications:** No certificate generation or verification
- **Payment & Monetization:** No paid courses, subscriptions, or payment processing
- **Live & Synchronous:** No WebRTC, live classes, virtual classrooms
- **Mobile-Native:** No iOS/Android native apps (responsive web only)
- **Predictive Analytics:** No AI-based dropout prediction or learner risk scoring
- **Internationalization:** English-only for MVP
- **Offline Access:** Always-online only; no offline lesson viewing or quiz attempts
- **Advanced Rate Limiting:** No distributed rate-limiting infrastructure (basic idempotency protection only)
- **GDPR Hard Delete:** No automatic learner data deletion; future policy TBD
- **Drag-and-Drop Authoring:** Form-based authoring only; no visual course builder

---

## MVP Definition

The **Minimum Viable Product** is a fully functional learning platform that:

1. **Allows instructors** to rapidly author and publish structured courses without configuration overhead
2. **Enables learners** to discover, enroll, and complete courses with transparent progress tracking
3. **Provides admins** with catalog governance and system-level analytics
4. **Enforces domain rules** (course lifecycle, role boundaries, enrollment deduplication, state machines)
5. **Guarantees data integrity** (append-only audit trails, deterministic grading, immutable records)
6. **Meets all acceptance criteria** (AC-01 through AC-10) with ≥80% test coverage

**MVP does NOT include** any of the out-of-scope features listed above. It is deliberately scoped to core functionality with no speculative features.

---

## Alternatives Considered

### Option A: Monolithic, Layered Architecture (CHOSEN)

**Description:**
- Single FastAPI application with strict layering: Domain → Config → Repository → Service → API
- Single React SPA with pages for learner, instructor, admin roles
- SQLite as single source of truth
- All state transitions and domain rules enforced in Service layer
- Audit trail maintained via append-only INSERT-only repository operations

**Advantages:**
- Simplest to implement and reason about
- Aligns with existing architecture documentation (docs/architecture.md)
- Easy to enforce architectural rules (import-linter catches violations)
- Single deployment unit
- Fast query/transaction logic
- Clear one-way dependency flow: Types → Config → Repo → Service → API → UI

**Disadvantages:**
- As scale grows, single backend could become bottleneck
- Quiz grading and progress aggregation queries may slow on large enrollments (1000+ learners)
- All domain logic in one process (no isolation)

**Best suited for:**
- MVP phase with <1000 concurrent users
- Teams prioritizing clarity and correctness over distributed scalability
- Projects with strict append-only/audit requirements
- Architectural simplicity and enforcement

**Rationale for selection:** Option A provides the right balance of simplicity, correctness, and auditability for an MVP. The monolithic layered approach aligns with existing LearnLab documentation and makes architectural rule enforcement straightforward. For the expected 100–500 learner MVP scale, performance is not a constraint.

---

### Option B: Modular Services (Layered Monolith + Future Microservices)

**Description:**
- Single FastAPI application organized into feature-based modules: `courses/`, `quizzes/`, `enrollments/`, `progress/`
- Each module owns its domain models, repository, and service layer
- Explicit contracts between modules
- Lazy-loaded React route components per role
- SQLite (shared, or split per module in future)

**Advantages:**
- Clearer module ownership boundaries within monolith
- Easier transition to microservices later
- Scales well to 20–30 engineers (each owns a module)
- Natural path for future service extraction

**Disadvantages:**
- Adds complexity upfront (inter-module contracts, communication patterns)
- Risk of over-engineering for MVP
- Harder to debug cross-module transactions
- SQLite doesn't support distributed transactions

**Rationale for rejection:** Option B introduces architectural overhead without corresponding benefit for MVP. While modularity is valuable at scale, it adds unnecessary complexity when team size is small and feature scope is clear. Monolithic approach allows faster initial delivery and cleaner architectural enforcement.

---

### Option C: Event-Driven (CQRS-Like) with Audit Events

**Description:**
- All user actions emit immutable events to an `events` table
- Read models computed asynchronously from event stream
- Quizzes, progress, enrollments derived from event stream (not direct updates)
- React frontend consumes derived read models

**Advantages:**
- Audit trail is primary source of truth
- Natural support for temporal queries ("What was progress on day X?")
- Append-only by design
- Scales well to event replay and analytics

**Disadvantages:**
- Significant complexity (eventual consistency, event processing)
- CQRS adds operational overhead (separate read/write models, eventual consistency bugs)
- Harder to debug (must trace through event log)
- Overkill for MVP unless compliance audits are primary driver

**Rationale for rejection:** While event-driven architecture has appeal for audit-heavy systems, it introduces operational complexity disproportionate to MVP needs. Option A's INSERT-only repository pattern provides sufficient auditability without the CQRS overhead. Event-driven architecture can be revisited if compliance requirements escalate or scale demands warrant it.

---

## Technical Architecture

### Architecture Pattern
**Monolithic, Layered** (Option A)

### Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| **Frontend** | React 18 + Vite + TypeScript + Tailwind CSS + shadcn/ui | Modern, type-safe, component-reusable, accessible |
| **Backend** | Python 3.12 + FastAPI + SQLAlchemy ORM | Fast async framework, excellent type hints, ORM for append-only enforcement |
| **Database** | SQLite + WAL mode | Lightweight, transactional, sufficient for MVP scale |
| **Testing** | pytest (Python) + Vitest (React) + Playwright (E2E) | Comprehensive coverage, aligned with industry standards |
| **CI/CD** | GitLab CI | Automated build, test, lint, architecture validation |

### Layering (One-Way Dependency Flow)

```
┌─────────────────────────────────────┐
│    Presentation (React + TypeScript) │
└──────────────────┬──────────────────┘
                   │ HTTP
┌──────────────────▼──────────────────┐
│  API Layer (FastAPI Routes + Auth)  │
│  - Request parsing & validation      │
│  - JWT token verification            │
│  - Role-based authorization          │
└──────────────────┬──────────────────┘
                   │
┌──────────────────▼──────────────────┐
│   Service Layer (Business Logic)    │
│  - Course state machine validation   │
│  - Quiz grading (deterministic)      │
│  - Progress tracking & snapshots     │
│  - Enrollment deduplication          │
│  - RBAC + resource ownership checks  │
└──────────────────┬──────────────────┘
                   │
┌──────────────────▼──────────────────┐
│ Repository Layer (SQLite Queries)   │
│  - Append-only INSERT operations     │
│  - Indexed read queries              │
│  - Transactional batch operations    │
└──────────────────┬──────────────────┘
                   │
┌──────────────────▼──────────────────┐
│  Config & Domain Types (Shared)     │
│  - Enums, dataclasses, constants    │
│  - Business rule definitions        │
│  - Error codes, exceptions          │
└─────────────────────────────────────┘
```

**Dependency rule:** Config ← Repo ← Service ← API ← UI  
**No circular imports** (enforced by `import-linter`)

### Authentication & Authorization

- **Protocol:** JWT bearer tokens
- **Token claims:** user_id, email, role (learner/instructor/admin)
- **Enforcement:** API controller verifies token signature and role; Service layer re-validates authorization for resource access
- **No client-supplied roles:** Roles embedded in JWT only; clients cannot override via headers or parameters

### Error Handling

**Standard error response format:**
```json
{
  "error": "Human-readable message",
  "code": "STABLE_ERROR_CODE",
  "details": {}
}
```

**HTTP status codes:**
- `200 OK` — successful GET/POST
- `201 Created` — resource created
- `400 Bad Request` — invalid input or validation failure
- `401 Unauthorized` — missing/invalid auth token
- `403 Forbidden` — authenticated but lacks permission
- `404 Not Found` — resource not found
- `409 Conflict` — domain rule violation (invalid state transition, duplicate enrollment, empty quiz, etc.)
- `500 Internal Server Error` — unrecoverable server error

**Domain-specific error codes (mapped to 409 Conflict):**
- `COURSE_NOT_READY_FOR_PUBLICATION` — course has zero lessons
- `QUIZ_NOT_READY` — quiz has zero questions
- `INVALID_COURSE_STATE_TRANSITION` — state machine violation
- `DUPLICATE_ENROLLMENT` — learner already enrolled in course
- `ENROLLMENT_NOT_ALLOWED` — course not PUBLISHED

### Append-Only Architecture

**Immutable tables:** `quiz_attempts`, `lesson_completions`, `enrollments`, `progress_snapshots`  
**Operations:** INSERT-only; no UPDATE or DELETE  
**Enforcement:**
- Repository layer provides only `.create()` method for these tables
- No `.update()` or `.delete()` methods exposed
- Hook `attempt-immutability-check` validates at commit time
- Code review enforces no UPDATE/DELETE on immutable tables

**State changes via new records:**
- Course state transitions recorded as new `course_state` records (or explicit audit rows)
- Best quiz score derived from MAX(score) in quiz_attempts
- Progress percentage computed from latest progress_snapshot

---

## Data Model Overview

### Core Entities

#### Users
- `id` (UUID, PK)
- `email` (string, unique)
- `password_hash` (string, never logged)
- `name` (string)
- `role` (enum: learner, instructor, admin)
- `created_at` (datetime)
- `updated_at` (datetime)

#### Courses
- `id` (UUID, PK)
- `title` (string)
- `description` (text)
- `category` (string)
- `difficulty` (enum: beginner, intermediate, advanced)
- `state` (enum: DRAFT, PUBLISHED, UNPUBLISHED, ARCHIVED)
- `created_by` (FK: Users.id)
- `created_at` (datetime)
- `updated_at` (datetime)

#### Modules
- `id` (UUID, PK)
- `course_id` (FK: Courses.id)
- `title` (string)
- `order` (int)
- `created_at` (datetime)

#### Lessons
- `id` (UUID, PK)
- `module_id` (FK: Modules.id)
- `title` (string)
- `content` (text, supports rich text + URLs)
- `order` (int)
- `created_at` (datetime)

#### Quizzes
- `id` (UUID, PK)
- `lesson_id` (FK: Lessons.id, nullable if quiz not yet assigned)
- `title` (string)
- `created_at` (datetime)

#### Questions
- `id` (UUID, PK)
- `quiz_id` (FK: Quizzes.id)
- `type` (enum: MCQ, TRUE_FALSE)
- `text` (string, question prompt)
- `options` (JSON or relational table, for MCQ: array of answer options with identifiers)
- `correct_answer` (identifier or boolean)
- `order` (int)
- `created_at` (datetime)

#### Enrollments
- `id` (UUID, PK)
- `learner_id` (FK: Users.id)
- `course_id` (FK: Courses.id)
- `unique constraint (learner_id, course_id)`
- `enrolled_at` (datetime)
- `created_at` (datetime)
- **Immutable:** INSERT-only

#### Lesson Completions
- `id` (UUID, PK)
- `learner_id` (FK: Users.id)
- `lesson_id` (FK: Lessons.id)
- `unique constraint (learner_id, lesson_id)`
- `completed_at` (datetime)
- `created_at` (datetime)
- **Immutable:** INSERT-only, idempotent (one completion per learner-lesson)

#### Quiz Attempts
- `id` (UUID, PK)
- `learner_id` (FK: Users.id)
- `quiz_id` (FK: Quizzes.id)
- `score` (int, 0–100 deterministic percentage)
- `answers` (JSON, learner's answers)
- `attempted_at` (datetime)
- `created_at` (datetime)
- **Immutable:** INSERT-only

#### Progress Snapshots
- `id` (UUID, PK)
- `learner_id` (FK: Users.id)
- `course_id` (FK: Courses.id)
- `completed_lessons` (int)
- `total_lessons` (int)
- `progress_percentage` (int, 0–100)
- `progress_band` (enum: 0-25, 25-50, 50-75, 75-100)
- `snapshot_at` (datetime, when snapshot was computed)
- `created_at` (datetime)
- **Immutable:** INSERT-only, new snapshot on each learner progress change

#### Audit Logs (Optional for MVP, but planned)
- `id` (UUID, PK)
- `entity_type` (string, e.g., "course", "enrollment", "quiz_attempt")
- `entity_id` (UUID)
- `action` (string, e.g., "created", "published", "deleted")
- `actor_id` (FK: Users.id, user who triggered action)
- `details` (JSON, non-sensitive details)
- `timestamp` (datetime)
- **Immutable:** INSERT-only, never expose UPDATE/DELETE

### Constraints & Rules

- **Enrollment:** UNIQUE(learner_id, course_id); learners cannot enroll twice in same course
- **Lesson Completion:** UNIQUE(learner_id, lesson_id); idempotent completion marking
- **Course State:** Valid transitions enforced: DRAFT → PUBLISHED → UNPUBLISHED → ARCHIVED (never reverse)
- **Quiz Score:** Integer 0–100; deterministic grading; no floating-point
- **Progress:** (completed_lessons / total_lessons) × 100, rounded to integer; always 0% if zero lessons completed

---

## External Integrations

### Integrations In Scope for MVP
**None.** LearnLab is a standalone system.

### Integrations Out of Scope (Future)
- LDAP, Okta, Google Workspace, Azure AD (identity federation)
- LTI (Learning Tools Interoperability)
- Canvas, Blackboard, Moodle API (LMS bridging)
- Stripe, PayPal (payment processing)
- SendGrid, AWS SES (email notifications)
- Twilio (SMS)
- Analytics platforms (Mixpanel, Segment)

---

## Edge Cases & Constraints

### Boundary Conditions

1. **Empty Quizzes:** Quiz must have ≥1 question before use. Reject quiz submission with `QUIZ_NOT_READY` (409) if empty.

2. **Empty Courses:** Course must have ≥1 module and ≥1 lesson before publication. Reject publication with `COURSE_NOT_READY_FOR_PUBLICATION` (409).

3. **Zero Quiz Score:** 0% is valid quiz score (e.g., all answers incorrect). Do not treat 0% as error or special failure state.

4. **Enrollment Windows:**
   - DRAFT courses: enrollment NOT allowed
   - PUBLISHED courses: enrollment allowed
   - UNPUBLISHED courses: no NEW enrollments, but existing enrollments persist
   - ARCHIVED courses: enrollment NOT allowed
   - Existing enrollments/learner data NOT deleted when course unpublished or archived

5. **Lesson Completion Without Quiz:** Lessons do NOT require quizzes. Learners can complete lessons with learning content but no quiz.

6. **Progress Calculation:** Progress = (completed_lessons / total_lessons) × 100%. If zero lessons completed, progress = 0%. Published courses always have ≥1 lesson (cannot divide by zero).

### Conflict Resolution & Concurrency

7. **Concurrent Lesson Completions:** Marking lesson complete must be idempotent. Two concurrent identical completion requests create only one logical completion record; both requests succeed. Enforce UNIQUE(learner_id, lesson_id) at database level.

8. **Concurrent Quiz Submissions:** Prevent duplicate simultaneous quiz submissions. Quiz submission must be idempotent and protected against concurrent duplicates. Retry of same submission returns existing result (no duplicate attempt). Use idempotency keys or transactional checks.

9. **Course State Race Condition:** Course state checked transactionally at enrollment creation. If publication and enrollment occur concurrently, enrollment succeeds ONLY if course is PUBLISHED when enrollment transaction commits. Never create enrollment for course ultimately in non-PUBLISHED state.

### Security & Data Protection

10. **PII Logging:** Sensitive learner information requiring protection:
    - Email address
    - Name
    - User identifiers
    - Quiz scores (when associated with identifiable learner)
    - Progress data (when associated with identifiable learner)
    - Enrollment information (when associated with identifiable learner)
    
    Application logs NEVER contain plaintext PII. Use non-sensitive internal IDs or redacted/masked values where correlation required. Do NOT log passwords, password hashes, auth tokens, or credentials.

11. **Access Control Enforcement:**
    - Instructors manage/view only their own courses
    - Instructors view learner progress/quiz info only for learners in their courses
    - Instructors CANNOT access unrelated learners' data
    - Learners view/modify only own learner data
    - Learners CANNOT view other learners' enrollments, progress, quiz attempts, personal info
    - Admins access system-level data required by role
    - Role and resource-ownership checks enforced at BOTH API/controller AND Service/domain layers

12. **Input Validation & Injection:** Validate all API inputs using typed request schemas and domain validation. Lesson content safely rendered so user-provided content cannot execute arbitrary scripts. Use safe HTML handling/escaping and restrictive Content Security Policy. Never allow arbitrary JavaScript in lesson content. Never rely solely on client-side validation.

13. **Rate Limiting:** No complex global rate-limiting infrastructure for MVP. Quiz submission endpoints protected by basic abuse prevention and idempotency. Unlimited legitimate quiz attempts acceptable (no per-learner attempt caps in MVP).

### Performance & Scalability

14. **Instructor Dashboard Load:** For course with ~500 enrolled learners, target response time <2 seconds under normal MVP conditions. Use pre-computed progress snapshots and indexed database queries. Avoid N+1 queries.

15. **Admin Analytics Load:** System-wide analytics target normal response time <3 seconds for expected MVP dataset. Use indexed queries and pre-computed aggregated data. Real-time streaming analytics NOT required.

16. **Data Retention:** Retain quiz attempts, lesson completions, enrollments, progress snapshots, audit records indefinitely for MVP. Do NOT automatically delete historical learning or audit records.

17. **Database Backup & Recovery:** Daily SQLite backups sufficient for MVP. Use SQLite WAL mode and transactional writes for reliability. Point-in-time recovery and sophisticated distributed backup infrastructure out of scope.

### Compliance & Audit

18. **Audit Trail Completeness:** Audit important state-changing and security-relevant actions:
    - User creation/role changes
    - Course creation/updates affecting business state
    - Course publication/unpublication/archival
    - Enrollment creation
    - Quiz submissions/attempts
    - Lesson completions
    - Progress state changes
    - Administrative actions
    - Authentication/security events (login/logout)
    
    Do NOT log credentials or plaintext PII.

19. **Audit Log Immutability:** Audit logs must be immutable and append-only. Store audit records in dedicated audit table/repository. Application code must NOT expose UPDATE or DELETE operations for audit records. Database/repository design safeguards against accidental modification.

20. **GDPR & Data Deletion:** Full hard deletion of historical learning/audit records NOT part of MVP. If learner requests account deletion, remove/anonymize personal identifying information where legally appropriate while preserving minimum immutable historical records required for audit/integrity. Do NOT silently delete quiz attempts, lesson completions, enrollments, audit history (violates append-only/audit requirements). Future production GDPR implementation should define exact retention, anonymization, legal-basis, deletion workflow.

---

## UI Context

### Design System

- **Framework:** React 18 + Vite + TypeScript
- **Styling:** Tailwind CSS (primary); CSS modules only when necessary
- **Component Library:** shadcn/ui (accessible, pre-built components)
- **Design approach:** Professional, clean LMS UI; prioritize usability and clarity over visual complexity
- **Accessibility:** WCAG 2.1 Level AA (semantic HTML, keyboard navigation, visible focus, accessible labels, appropriate contrast, accessible form/error states)
- **Internationalization:** English-only for MVP
- **Responsiveness:** Desktop-first (primary viewports 1920×1080, 1440×900); responsive support for tablet (768px+) and mobile (375px+)

### Primary User Journeys

#### Learner
1. Browse/search course catalog → view course details → enroll in PUBLISHED course
2. View "My Courses" dashboard → select course → navigate modules/lessons
3. Complete lessons → view current progress and progress band visualization
4. Attempt quiz → submit answers → receive deterministic score/results immediately

**Key screens:**
- Course catalog (searchable, filterable by category/difficulty)
- Course detail view (modules, lessons, enrollment button)
- Learner dashboard ("My Courses", progress per course)
- Lesson view (content + quiz if present)
- Quiz view (ordered questions, submit button, score display post-submission)

#### Instructor
1. Create course (title, description, category, difficulty) → add modules → add lessons → add quiz
2. Add quiz questions (MCQ/TRUE_FALSE) → configure correct answers → publish course
3. Manage published course (view, unpublish, archive) → view enrolled learners
4. View learner progress aggregated by progress band (0–25%, 25–50%, etc.)

**Key screens:**
- Instructor dashboard (course list, create button, publish status)
- Course creation/edit form
- Module/lesson management UI
- Quiz builder (question editor, answer configuration)
- Learner progress view (progress bands, learner list)

#### Admin
1. View/manage users and assign roles
2. Manage course lifecycle (publish, unpublish, archive)
3. View system-level enrollment analytics (total enrollments, courses, learners)

**Key screens:**
- Admin dashboard (user management, course management, analytics summary)
- User management (list, role assignment)
- Course management (lifecycle controls)
- Analytics view (enrollment counts, engagement summary)

### Key UI Components

#### Course Catalog
- List of PUBLISHED courses
- Search by title/keyword
- Filter by category
- Filter by difficulty
- Pagination for large result sets
- "Enroll" button for each course (if learner not enrolled)

#### Progress Visualization
- Exact percentage (e.g., "45%")
- Progress bar (visual fill)
- Progress-band label (e.g., "25–50%")
- Accessible indicators (do NOT rely on color alone)

#### Quiz Interface
- Single-page quiz with questions displayed in ordered list
- Clear question prompts
- Answer options (radio buttons for MCQ, yes/no for TRUE_FALSE)
- Submit button
- Score display post-submission (percentage, band, correct/incorrect result)
- Do NOT expose correct answers before submission

#### Instructor Authoring
- Form-based authoring (NOT drag-and-drop builder)
- Clear forms/workflows: Course → Modules → Lessons → Quiz → Questions
- Validation and error feedback
- Prioritize correctness and ease of authoring over advanced visual editing

#### Authentication
- Login screen (email + password)
- Registration screen (email + password + name + role selection)
- Role selection protected by authorization (admins cannot self-assign admin role)

---

## Non-Functional Requirements

| ID | Requirement | Notes |
|----|-------------|-------|
| **NFR-01** | Quiz scores are deterministic integers; no floating-point | All grading logic must use integer division only |
| **NFR-02** | Quiz attempts, lesson completions, enrollments are append-only | INSERT-only; no UPDATE/DELETE |
| **NFR-03** | Learner PII never logged in plaintext | Email, name, scores, progress all redacted/masked in logs |
| **NFR-04** | Auth enforced at controller layer; learner/instructor/admin roles separated | JWT bearer token; role verification at API and Service layers |
| **NFR-05** | Database migrations are append-only | Schema changes forward-compatible only; no destructive drops |
| **NFR-06** | Structured JSON logs with correlation IDs | All logs machine-readable; include request/trace IDs for debugging |
| **NFR-07** | Health endpoint responds within 1 second of startup | `/health` should return 200 within 1 second after boot |
| **NFR-08** | Architecture rules enforced | import-linter validates layering; no circular imports |

---

## Open Questions & Assumptions

### Assumptions Made

1. **Lesson Content Format:** Assumed plain/rich text + URLs sufficient for MVP; no native video hosting, SCORM, or advanced media.

2. **Quiz Question Format:** Assumed MCQ and TRUE_FALSE sufficient; no essay, short-answer, or code-based questions.

3. **Progress Snapshots:** Assumed pre-computed snapshots (updated on each lesson completion) are preferred over on-demand calculation for read performance.

4. **SQLite for MVP:** Assumed SQLite sufficient for <1000 learners; future scale may require PostgreSQL or similar.

5. **User Registration:** Assumed self-registration with manual role assignment is acceptable; no bulk directory import or LDAP.

6. **Idempotency:** Assumed use of idempotency keys or transactional checks sufficient for concurrent request protection; no distributed locking infrastructure.

### Questions for Future Clarification

1. **Analytics Retention:** How long should detailed learner/quiz/progress analytics be retained (e.g., 1 year, forever)? Affects archival policy.

2. **Course Versioning:** Should instructors be able to create new versions of published courses, or publish updates in-place? (Versioning is out of scope for MVP but useful for future.)

3. **Lesson Ordering:** Should module/lesson ordering be numeric (1, 2, 3) or support flexible reordering (drag-and-drop)? MVP uses numeric only.

4. **Learner Communication:** Future: should learners be able to message instructors, or post to course discussion forums?

5. **Certificate Generation:** Future: should learners receive certificates upon course completion?

6. **Custom Branding:** Should instructors be able to customize course branding (colors, logos), or use system-default UI?

---

## Success Criteria for BRD Approval

This BRD is considered complete and approved when:

1. **All 5 dimensions** are documented and confirmed
2. **Alternatives** are presented with rationale for chosen approach
3. **All AC (AC-01 through AC-10)** are referenced and defined
4. **All NFR (NFR-01 through NFR-08)** are captured
5. **Data model** is detailed with all entities and constraints
6. **UI context** is specified with primary user journeys and key components
7. **Edge cases** and failure scenarios are documented
8. **Error handling** and API contracts are defined
9. **Append-only/audit architecture** is explicitly specified
10. **Out-of-scope items** are clearly listed to prevent scope creep

---

## Next Steps

Upon approval of this BRD:

1. **Run `/spec`** to decompose BRD into user stories (S-001, S-002, ..., S-NNN)
2. **Create dependency graph** to identify story blocking relationships
3. **Generate features.json** with story metadata (layer, group, estimate)
4. **Run `/design`** to create API contracts, data schemas, and UI mockups
5. **Run `/build` or `/implement`** to generate backend and frontend code with agent teams
6. **Run `/test`** to create test plans and Playwright E2E tests
7. **Run `/evaluate`** to verify sprint contracts and acceptance criteria
8. **Loop with `/auto`** to ratchet quality upward iteratively

---

**BRD Status:** Ready for approval  
**Document Version:** 1.0  
**Last Updated:** 2026-10-05
