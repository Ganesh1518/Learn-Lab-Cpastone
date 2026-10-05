# LearnLab Story Dependency Graph

## Overview

This dependency graph organizes stories into execution groups. Stories within the same group can execute in parallel; stories in later groups depend only on stories from earlier groups. No circular dependencies exist.

## Dependency Groups

### Group A: Foundations (No Dependencies)

Stories that can execute immediately, before any other stories.

| Story ID | Title | Layer | Dependencies |
|----------|-------|-------|--------------|
| E1-S1 | User Registration with Email and Password | API | None |
| E1-S2 | User Login with JWT Token | API | None |
| E1-S3 | Role-Based Access Control Enforcement | Service | None |
| E5-S3 | Append-Only Audit Trail for Compliance | Repository | None |

**Rationale:** Authentication, RBAC, and audit infrastructure are foundational and have no external dependencies. All other features depend on these.

---

### Group B: Core Domain Features (Depends on Group A)

Stories that build on authentication and authorization from Group A.

| Story ID | Title | Layer | Dependencies |
|----------|-------|-------|--------------|
| E2-S1 | Create Course with Metadata | API | E1-S2 (user must be logged in) |
| E2-S2 | Add Modules and Lessons to Courses | API | E2-S1 (course must exist) |
| E2-S3 | Course Lifecycle Management | Service | E2-S2 (modules/lessons must exist before publication) |
| E3-S1 | Browse and Search Published Courses | API | E1-S2, E2-S3 (need auth, published courses) |
| E4-S1 | Create and Manage Quizzes | API | E2-S2 (lessons must exist to attach quizzes) |

**Rationale:** Course authoring, lifecycle, and quiz creation require authentication. Course browsing requires published courses. Quiz creation requires lessons.

---

### Group C: Learner Engagement (Depends on Group B)

Stories that enable learners to interact with courses.

| Story ID | Title | Layer | Dependencies |
|----------|-------|-------|--------------|
| E3-S2 | Learner Enrollment in Courses | API | E3-S1 (published courses must exist), E1-S2 (user auth) |
| E5-S1 | Mark Lessons Complete and Track Progress | Service | E3-S2 (learner must be enrolled first) |

**Rationale:** Learners can only enroll in published courses (Group B). Progress tracking requires active enrollments.

---

### Group D: Advanced Features (Depends on Group C)

Stories that depend on learner engagement and progress tracking.

| Story ID | Title | Layer | Dependencies |
|----------|-------|-------|--------------|
| E4-S2 | Submit Quiz and Deterministic Grading | Service | E4-S1 (quiz must exist), E3-S2 (learner must be enrolled) |
| E5-S2 | Instructor and Admin Analytics Dashboards | API | E5-S1 (progress snapshots must exist) |

**Rationale:** Quiz submission requires enrolled learners. Analytics requires tracked progress data.

---

## Mermaid Dependency Diagram

```mermaid
graph TD
    A1["E1-S1: User Registration<br/>API"]
    A2["E1-S2: User Login<br/>API"]
    A3["E1-S3: RBAC<br/>Service"]
    A4["E5-S3: Audit Trail<br/>Repository"]
    
    B1["E2-S1: Create Course<br/>API"]
    B2["E2-S2: Modules/Lessons<br/>API"]
    B3["E2-S3: Lifecycle<br/>Service"]
    B4["E3-S1: Browse Courses<br/>API"]
    B5["E4-S1: Create Quiz<br/>API"]
    
    C1["E3-S2: Enrollment<br/>API"]
    C2["E5-S1: Progress Tracking<br/>Service"]
    
    D1["E4-S2: Quiz Submission<br/>Service"]
    D2["E5-S2: Analytics<br/>API"]
    
    A1 --> B1
    A2 --> B1
    A2 --> B4
    A3 --> B1
    A4 --> B1
    
    B1 --> B2
    B2 --> B3
    B2 --> B5
    B3 --> B4
    
    B4 --> C1
    A2 --> C1
    C1 --> C2
    
    B5 --> D1
    C1 --> D1
    C2 --> D2
```

---

## Parallelization Strategy

### Phase 1: Foundations (Day 1-2)
- Implement Group A stories in parallel (Auth, RBAC, Audit)
- These create the groundwork for all subsequent work
- Estimated effort: 2-3 days

### Phase 2: Core Domain (Day 3-6)
- Implement Group B stories in parallel where possible
- E2-S1 and E2-S2 have a sequence dependency (create then add modules)
- E2-S3 depends on E2-S2
- E3-S1 and E4-S1 can start once E2-S2 is complete
- Estimated effort: 3-4 days

### Phase 3: Learner Engagement (Day 7-8)
- Implement Group C stories (enrollment, progress tracking)
- Both depend on Group B completion
- Can execute in parallel with each other
- Estimated effort: 2 days

### Phase 4: Advanced Features (Day 9-10)
- Implement Group D stories (quiz submission, analytics)
- E4-S2 depends on both E4-S1 and E3-S2
- E5-S2 depends on E5-S1
- Estimated effort: 2 days

---

## Circular Dependency Check

Validation confirms:
- No story depends on itself (directly or transitively)
- All Group B stories depend only on Group A
- All Group C stories depend only on Groups A-B
- All Group D stories depend only on Groups A-C
- Graph is acyclic and forms a strict partial order

---

## Notes for Builders

1. **Group A must complete first:** All foundational stories must pass acceptance criteria before Group B can begin integration testing.

2. **Sequence within groups:** While Group B can parallelize, some stories have internal dependencies:
   - E2-S1 (create course) → E2-S2 (add modules/lessons)
   - E2-S2 → E2-S3 (publish) OR E4-S1 (add quiz)
   - E4-S1 → D1 (quiz submission in Phase 4)

3. **Integration points:** Pay special attention to:
   - E1-S3 (RBAC) validation in E2-S1, E3-S2, E5-S2
   - E5-S3 (audit) integration in E2-S3, E3-S2, E4-S2, E5-S1
   - E3-S1 (course browsing) filtering logic for PUBLISHED state from E2-S3

4. **Testing strategy:** Each group should have comprehensive unit tests before integration testing with the next group.

---

**Status:** Ready for implementation  
**Last Updated:** 2026-10-05
