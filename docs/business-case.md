# LearnLab — Business Case

## Problem Statement

Educational institutions and independent instructors lack a lightweight, accessible platform to author, publish, and manage online courses. Existing LMS platforms are expensive, feature-heavy, and difficult to configure for small-scale use. Learners struggle to find quality curated courses and track their progress across multiple learning paths.

## Target Users

1. **Instructors** — educators who want to create and publish structured courses with minimal setup overhead
2. **Learners** — students seeking self-paced online learning with progress tracking and quizzes
3. **Admins** — curriculum managers responsible for course catalog governance and learner analytics

## Success Metrics

- Instructors can author a 5-module course in < 30 minutes
- Learners can enroll, complete lessons, and track progress without friction
- System supports deterministic, fair quiz grading with attempt history
- All quiz attempts and lesson completions are immutable (audit trail)
- Role-based access control strictly enforces learner/instructor/admin boundaries

## Domain Rules

### Course Lifecycle
- Courses progress through states: `DRAFT` → `PUBLISHED` → `UNPUBLISHED` → `ARCHIVED`
- Only PUBLISHED courses are visible to learners; only DRAFT courses can be edited by instructors
- Transitions are validated; invalid state changes raise `InvalidCourseStateException`

### Enrollment
- One enrollment per learner-course pair (no duplicate enrollments)
- Learners can only access courses they are enrolled in
- Learners cannot access other learners' progress or quiz attempts

### Quiz Grading
- Quizzes support MCQ (single correct answer) and TRUE/FALSE questions
- Grading is deterministic: no floating-point calculations, integer percentages only
- Learners can attempt quizzes multiple times; best score is retained
- All quiz attempts are append-only; scores are immutable

### Progress Tracking
- Progress = (completed_lessons / total_lessons) × 100%
- Progress bands: 0–25%, 25–50%, 50–75%, 75–100%
- Progress snapshots are computed per learner per course and retained for reporting

## Value Proposition

**For Instructors:** Rapid course creation with minimal technical overhead; audience analytics.

**For Learners:** Lightweight, ad-hoc learning with transparent progress tracking and fair quiz grading.

**For Admins:** Governance, course approval workflows, and enrollment analytics in one unified console.

## Scope

### In Scope
- Course authoring (modules, lessons, quizzes)
- Learner enrollment and progress tracking
- Deterministic quiz grading with multi-attempt support
- Role-based access control (learner/instructor/admin)
- Course publication and catalog management
- Basic analytics (enrollment, completion rates, quiz scores)

### Out of Scope
- Real video streaming / CDN
- Payment processing / paid courses
- Live virtual classes / WebRTC
- Proctoring / anti-cheat
- Certification generation
- SSO / SAML integration
- Mobile-native applications

## Technical Constraints

1. **Append-only architecture** — all user actions (quiz attempts, lesson completions, enrollments) are logged immutably
2. **Deterministic grading** — no floating-point math; all scores are integers
3. **No PII in logs** — email, phone, performance data never logged in plaintext
4. **Structured logging** — JSON logs with request correlation IDs
5. **Health endpoint** — responds within 1 second of startup
6. **Architectural enforcement** — tests validate layering (Types → Config → Repo → Service → API)
