# Fix Loops — Autonomous Healing & Iteration

Record of autonomous fix loops run by Claude Code during `/auto` ratcheting phases.

Each fix loop documents:
- **Story:** Which AC/feature being fixed
- **Problem:** What failed (test, coverage, design score, architecture)
- **Fix:** What change was applied
- **Result:** Did it pass?
- **Iteration:** Which of 1–5 attempts

---

## Format

```markdown
## Fix Loop 1 — AC-01: Learner Enrollment

**Date:** 2026-10-06
**Duration:** 8 minutes
**Iteration:** 2 of 5

### Problem
Test `test_ac_01_learner_enroll_published_course` failing:
```
AssertionError: assert True == False
  at tests/test_enrollment.py:42
```

### Analysis
Enrollment service not checking if course is PUBLISHED.

### Fix Applied
Added state check in `EnrollmentService.enroll()`:
```python
if course.state != "PUBLISHED":
    raise InvalidCourseStateException("Cannot enroll in non-published course")
```

### Result
✓ PASS — Test now passes, coverage 85% (up from 82%)

### Commit
`feat(AC-01): Add course state validation to enrollment service`
```

---

## Index

- (No fix loops recorded yet; will populate as `/auto` runs)

---

## Ratchet Memory

The harness learns from failures via `learned-rules.md`. Each fix loop contributes:
- Rules to enforce (encoded as hooks, skills, tests)
- Patterns to avoid (documented in knowledge-deposits.md)
- Common bugs (tagged in issue tracker)

**See docs/knowledge-deposits.md for accumulated lessons.**
