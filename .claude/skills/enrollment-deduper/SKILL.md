---
name: enrollment-deduper
description: Duplicate-prevention and idempotent-insert patterns for LearnLab (AC-01, and the shared SAVEPOINT pattern reused across enrollment/lesson-completion/quiz-attempt). Read before writing any "insert, or return existing on duplicate" logic.
---

# Enrollment Deduper Skill

## The pattern: DB constraint is the source of truth, never check-then-insert

A naive implementation of "one enrollment per learner-course pair" looks like:

```python
# ❌ WRONG — has a race window
existing = await self._repo.find(learner_id, course_id)
if existing:
    raise DuplicateEnrollmentException()
await self._repo.insert(learner_id, course_id)
```

The `await` between the check and the write is a window where two concurrent requests can both pass the check before either writes. The correct pattern relies on a `UNIQUE` constraint and catches the resulting `IntegrityError`:

```python
# ✓ RIGHT
try:
    enrollment = await self._repo.append(learner_id=learner_id, course_id=course_id)
except IntegrityError as exc:
    raise DuplicateEnrollmentException() from exc
```

This exact race class was first found in the login rate limiter (`docs/knowledge-deposits.md`), then deliberately designed around from the start for enrollment, and the same shape was reused again for lesson completion and quiz attempts. If you're implementing a new "dedupe this action" feature anywhere in this codebase, this is the pattern to copy — don't reinvent a check-then-insert.

## The extra wrinkle: also checking a *second* condition atomically

Enrollment has a second requirement beyond dedup: the course must be PUBLISHED at the moment of insert, not just at some earlier check. The real implementation folds both the state-check and the uniqueness check into a single `INSERT ... SELECT` statement:

```python
select_stmt = select(literal(new_id), literal(learner_id), Course.id, literal(enrolled_at)) \
    .where(Course.id == course_id, Course.state == CourseState.PUBLISHED)
stmt = insert(Enrollment).from_select(["id", "learner_id", "course_id", "enrolled_at"], select_stmt)
result = await self._session.execute(stmt)
if result.rowcount == 0:
    return None  # course wasn't PUBLISHED (or didn't exist) — no await gap for a race
```

If you need to combine a uniqueness check with another condition, this single-statement `INSERT ... SELECT` shape — not two separate checks — is how to keep it race-free.

## Idempotent *content* dedup (a different problem, same SAVEPOINT tool)

Lesson completion and quiz attempts use a related but distinct pattern: "insert, or return the existing row" rather than "insert, or reject." Use `begin_nested()` (a SAVEPOINT) around the insert, not a full `session.rollback()` on the `IntegrityError` — rollback expires every other ORM object already loaded in the request and causes confusing `MissingGreenlet` crashes elsewhere. See `docs/knowledge-deposits.md` "Idempotent Append-Only Inserts" for the full writeup and the canonical code shape.

## Don't forget the concurrency test

A sequential test (call the method twice in a row) proves the DB constraint exists, but does **not** prove the race is actually closed — concurrent requests behave differently from sequential ones. Pair a sequential real-DB test with a genuine `asyncio.gather`-based concurrency test using a repository double that actually yields (`await asyncio.sleep(0)`), per `test_enrollment_concurrency.py`.
