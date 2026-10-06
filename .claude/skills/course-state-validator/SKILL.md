---
name: course-state-validator
description: Course lifecycle state-machine rules for LearnLab (AC-04, AC-08) — valid transitions, the owner/admin role split, and the publish-readiness guard. Read before touching anything that changes a course's state.
---

# Course State Validator Skill

## The state machine

```
DRAFT → PUBLISHED → UNPUBLISHED → ARCHIVED
```

One-way, no skipping, no reversing. Any other transition (including no-ops like `DRAFT → DRAFT`) raises `InvalidCourseStateTransitionException` with a 409 status. There is exactly one place allowed to write `course.state`: `CourseStateService`. Everything else — routers, other services, scripts — must go through it. `.claude/hooks/course-publish-gate.js` enforces this at write-time by blocking a direct `course.state = ...` assignment anywhere else.

## The role split (asymmetric, deliberate)

| Transition | Who |
|---|---|
| `DRAFT → PUBLISHED` | Owning instructor only (`require_strict_owner` — **admin does not bypass**) |
| `PUBLISHED → UNPUBLISHED` | Admin only (not the owning instructor) |
| `UNPUBLISHED → ARCHIVED` | Admin only |

This is not a uniform "admin can do anything, instructor can do their own" rule — it's intentionally split so that unpublishing/archiving (removing something from learners) requires a governance decision, while publishing (adding content) stays with the content owner. Don't simplify this to one rule.

## The publish-readiness guard

A course cannot transition to `PUBLISHED` unless it has ≥1 module containing ≥1 lesson. Violating this raises `COURSE_NOT_PUBLISHABLE` (409) — use this exact error code (from `specs/design/api-contracts.md`, the authoritative later-stage contract), not an earlier BRD draft's `COURSE_NOT_READY_FOR_PUBLICATION`, if the two specs ever appear to disagree.

**Test both halves of this guard separately**: zero modules, *and* a module with zero lessons. A project-specific gap once existed where only the zero-modules case was ever actually exercised in tests (the zero-lessons case was asserted via a UI message check that never created the scenario) — check `claude-progress.txt` for whether this has been closed before assuming it's covered.

## Audit trail

Every transition should produce an audit entry (who, when, from-state, to-state) via `AuditService.log_course_state_changed` or equivalent — a state change with no audit trail is itself a defect in this domain, not just a nice-to-have.
