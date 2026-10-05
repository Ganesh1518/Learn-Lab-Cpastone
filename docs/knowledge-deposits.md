# LearnLab — Knowledge Deposits

Recurring patterns, mistakes, and lessons learned encoded into hooks, skills, and rules.

---

## Quiz Answer-Key Leak — Caught by Security Review, Fixed, Re-Verified (Group D)

**Mistake:** `QuizAttemptService.submit_attempt`'s grading loop built `correct_answers` by recording every question's `correct_answer` unconditionally — regardless of whether the learner answered it, answered it right, or left it blank:
```python
# ❌ WRONG
for question in questions:
    question_id = str(question.id)
    submitted = answers.get(question_id)
    if submitted is not None and _is_correct(question, submitted):
        correct_count += 1
    correct_answers[question_id] = question.correct_answer  # always runs
```
This returned the **complete answer key** on every `POST /quizzes/{id}/attempts` and `GET /quizzes/{id}/attempts/{attempt_id}` call — a learner could submit a blank/garbage attempt and get every answer back, defeating multi-attempt grading entirely.

**Solution:** only reveal `correct_answer` for a question the learner actually submitted an answer for *and* got wrong:
```python
# ✓ RIGHT
def _wrong_answer_corrections(questions, answers) -> dict[str, str]:
    corrections = {}
    for question in questions:
        question_id = str(question.id)
        submitted = answers.get(question_id)
        if submitted is not None and not _is_correct(question, submitted):
            corrections[question_id] = question.correct_answer
    return corrections
```
Check the actually-approved UI contract (the validated mockup, `api-contracts.md`) for what's authorized — don't infer "give the learner something generically useful" when the spec says something narrower.

**Why this matters beyond this one bug:** this made it all the way through implementation, 203 passing tests, 96% coverage, and a clean type-check before a security review caught it — none of the correctness tests happened to assert on *scope* of what's returned, only on score correctness. **Lesson for test design:** when a response shape includes sensitive derived data, write at least one test asserting the negative case (what must NOT be present), not just the positive case (what IS correct) — a blank-submission test would have caught this immediately, and is now in the suite (`test_blank_submission_never_leaks_the_full_answer_key`).

**Accepted residual (documented, not fixed):** `get_attempt` recomputes corrections from live question state, not a point-in-time snapshot from submission. If an instructor edits a question's answer key after a learner submits, a later retrieval could show a different (but never broader — still bounded to "answered and now mismatched") result than what submission showed. Not exploitable today; revisit if question-editing-after-publish becomes common.

---

## Idempotent Append-Only Inserts: Use SAVEPOINT, Not Session Rollback (Group C)

**Context:** `LessonCompletionRepository.append()` needs "insert, or return the existing row if the unique constraint already caught a duplicate" — the same idempotent-append shape Group D's quiz-attempt handling (E4-S2) will likely need too.

**Mistake (would-have-been):** catching the `IntegrityError` from the duplicate insert and calling a full `session.rollback()` before reading the existing row.

**Problem:** `AsyncSession.rollback()` expires every ORM object already loaded elsewhere in that request (e.g. the caller's already-fetched `enrollment`). The *next* time anything touches an expired attribute, SQLAlchemy's async ORM throws `MissingGreenlet` instead of lazy-loading cleanly — a confusing failure far from its real cause.

**Solution:**
```python
# ✓ RIGHT
try:
    async with self._session.begin_nested():  # SAVEPOINT, not the whole transaction
        self._session.add(completion)
        await self._session.flush()
except IntegrityError:
    existing = await self._get_by_learner_and_lesson(learner_id=learner_id, lesson_id=lesson_id)
    if existing is None:
        raise  # constraint fired for some other reason — invariant violation, fail loudly
    return existing, False
return completion, True
```
`begin_nested()` opens a SAVEPOINT; only the failed insert unwinds on error, not the whole session's already-loaded state.

**Also note:** the `if existing is None: raise` branch is the same "don't silently swallow an invariant violation" rule as the bare-`assert` lesson above — re-raise rather than guessing.

**Revisit for:** Group D's quiz-attempt idempotency (E4-S2) almost certainly needs this exact shape — check this entry before reinventing it.

**Update (Group D):** confirmed — `QuizAttemptRepository.append()` now uses this exact SAVEPOINT/IntegrityError shape, making it 3x-duplicated across `EnrollmentRepository`, `LessonCompletionRepository`, and `QuizAttemptRepository`. Not extracted into a shared helper yet (deferred as technical debt per code review); worth extracting into a reusable `idempotent_append()` utility if a 4th occurrence shows up.

---

## Login Rate Limiter — Accepted Concurrency Limitation (Group A)

**Context:** Three rounds of review on `backend/src/service/auth_service.py`'s `_LoginRateLimiter`:

1. **Round 1:** Login rate limiting was missing entirely (explicit AC in `specs/stories/E1-S2.md`, not deferred scope per the BRD). Fixed: added `_LoginRateLimiter`, 5 attempts/15min, 429 `RATE_LIMITED`.
2. **Round 2:** The round-1 fix had a TOCTOU race — `check()` and `record_failure()` were separate calls straddling an `await`, so concurrent requests could all pass the check before any recorded a failure, bypassing the limit entirely. Fixed: merged into one synchronous `check_and_reserve()` called before the yielding await, exploiting asyncio's cooperative scheduling (sync code can't be preempted) instead of adding a lock.
3. **Round 3:** The round-2 fix introduced a narrower, accepted limitation rather than a defect.

**Accepted limitation (do not re-open for this):**
- Reservations are optimistic: every `check_and_reserve()` call reserves a slot before the outcome is known.
- `clear()` wipes the whole `(email, IP)` bucket on any success, not just the caller's own reservation.
- Under concurrent requests for the *same* (email, IP), a successful login can erase a sibling request's still-in-flight failed-attempt record, and a burst of 6+ truly simultaneous correct-password requests could see trailing ones rejected before an earlier one resolves.
- **Why this is acceptable:** it only affects the limiter's precision under same-account concurrent traffic. It does not weaken authentication — laundering a failure this way requires a concurrent *success* on the same credentials, which an attacker without the password cannot produce. No additional password guesses are gained.
- **Why we stopped here:** three review rounds on one file is diminishing returns; this finding's severity was already disputed between the security review (low, availability-only) and the clean-code review (same mechanic, framed as "should fix"). Decided to document rather than chase a fourth round.
- **Revisit if:** real-world concurrent-login patterns (e.g., SSO redirect storms, flaky mobile retry logic) make this user-visible, or if the limiter is ever moved to a shared store (Redis) for multi-process deployment — the same-bucket-clear design should be reconsidered at that point anyway.

**Also encoded:** the limiter is in-memory/single-process only (no Redis) — correct for the current single-container MVP deployment, but each worker/process would get its own independent budget if ever scaled horizontally. Tracked, not fixed, per the same MVP-scope reasoning as other deferred infra in this project.

---

## Bare `assert` for Production Invariants — Recurring Across Story Groups

**Mistake:** Using a bare `assert` statement to guard a production invariant (e.g. "this value can't be None because X relationship guarantees it").

**Problem:**
```python
# ❌ WRONG
updated = await self._repository.update_state(course_id, target_state)
assert updated is not None  # "the course existed moments ago"
return StateTransitionResult(course=updated, ...)
```
`assert` statements are stripped entirely when Python runs with `-O`/`PYTHONOPTIMIZE` (a real deployment configuration, not a hypothetical). If the invariant is ever actually violated — a genuine bug elsewhere, a race condition, a repository returning an unexpected value — the code silently continues with `updated=None` wrapped in a success-shaped result, instead of failing loudly. This turns a loud, debuggable bug into a silent, hard-to-trace one.

**Solution:**
```python
# ✓ RIGHT
updated = await self._repository.update_state(course_id, target_state)
if updated is None:
    # Invariant violation, not an expected "not found" input — fails loudly and
    # deterministically regardless of -O/PYTHONOPTIMIZE.
    raise CourseNotFoundException()
return StateTransitionResult(course=updated, ...)
```
Use the project's existing `DomainError` subclass pattern (`src/types/errors.py`) — reuse an existing exception if one fits (e.g. `*NotFoundException`), rather than inventing a new one for every invariant check.

**Why this kept recurring:** this exact anti-pattern was found and fixed once in Group A (`auth_service.py`'s `update_role`), but reappeared independently three more times in Group B (`course_state_service.py`, `quiz_service.py` ×2) — in code written by a different generator pass that didn't have this specific lesson available to it as an explicit rule, only as a buried detail in Group A's review history. One of the new instances even had a comment claiming to "mirror the auth_service.py pattern," which was true of the *old, already-fixed* version of that file — a sign that copying an existing code shape without checking whether that shape itself was still current is a real failure mode for generated code.

**Enforcement going forward:** check new service-layer code for bare `assert` statements guarding anything other than test code before considering a story group done. Consider a dedicated lint rule (`ruff`'s `S101`/`flake8-bandit` assert check, or a project-specific grep in CI) if this recurs a fourth time.

---

## Quiz Grading Determinism

**Mistake:** Using floating-point division for quiz scores.

**Problem:**
```python
# ❌ WRONG
score = (correct_count / total_questions) * 100  # Returns 66.666...
```

**Solution:**
```python
# ✓ RIGHT
score = (correct_count * 100) // total_questions  # Returns integer 66
```

**Enforcement:** Hook `check-function-length.js` validates quiz grading implementation; arithmetic must use integer division.

**Rule:** NFR-01 — Quiz scores are deterministic integers; no floating-point.

---

## Append-Only Audit Trail

**Mistake:** Updating quiz attempt records to reflect retakes or score corrections.

**Problem:**
```python
# ❌ WRONG
quiz_attempt = QuizAttempt.find(attempt_id)
quiz_attempt.score = 95  # UPDATE (non-append-only)
db.save(quiz_attempt)
```

**Solution:**
```python
# ✓ RIGHT
# Insert new attempt row, never UPDATE
new_attempt = QuizAttempt(
    quiz_id=quiz_id,
    learner_id=learner_id,
    score=95,
    timestamp=now()
)
db.insert(new_attempt)

# Query: SELECT MAX(score) FROM quiz_attempts WHERE quiz_id=? AND learner_id=?
```

**Enforcement:** Hook `attempt-immutability-check` scans migrations and code for UPDATE statements on `quiz_attempts`, `lesson_completions`, `enrollments` tables.

**Rule:** NFR-02 — Quiz attempts, lesson completions, enrollments are append-only.

---

## PII in Logs

**Mistake:** Logging learner email, phone, or performance data in plaintext.

**Problem:**
```python
# ❌ WRONG
logger.info(f"Learner {learner.email} scored {score} on quiz {quiz_id}")
# Log output: "Learner john@example.com scored 85% on quiz 5"
```

**Solution:**
```python
# ✓ RIGHT
logger.info(f"Learner {learner.id} scored {score} on quiz {quiz_id}")
# Log output: "Learner 42 scored 85% on quiz 5"

# Or use structured logging:
logger.info("quiz_attempt", extra={
    "learner_id": learner.id,  # Use ID, not email
    "score": score,
    "quiz_id": quiz_id,
    "correlation_id": request.headers.get("X-Correlation-ID")
})
```

**Enforcement:** Hook `pii-log-check` scans code for patterns: `learner.email`, `learner.phone`, `user.password`, etc. in log statements.

**Rule:** NFR-03 — Learner PII never logged in plaintext.

---

## Role-Based Access Control (RBAC)

**Mistake:** Checking roles only at API layer; service layer trusts caller.

**Problem:**
```python
# ❌ WRONG
@app.get("/instructor/courses/{course_id}/learners")
def get_learners(course_id, user: User = Depends(get_current_user)):
    # Check at API layer
    if user.role != "INSTRUCTOR":
        raise PermissionError
    
    # Service layer trusts user is INSTRUCTOR
    return service.get_learners_for_course(course_id, user.id)
```

**Solution:**
```python
# ✓ RIGHT
@app.get("/instructor/courses/{course_id}/learners")
def get_learners(course_id, user: User = Depends(get_current_user)):
    # Check at API layer (defense-in-depth)
    if user.role != "INSTRUCTOR":
        raise PermissionError
    
    # Service layer re-validates (defense-in-depth)
    return service.get_learners_for_course(course_id, user.id)

# In service layer:
class InstructorService:
    def get_learners_for_course(self, course_id: str, instructor_id: str) -> List[Learner]:
        # Verify instructor owns this course
        course = self.course_repo.get(course_id)
        if course.instructor_id != instructor_id:
            raise PermissionError("Instructor does not own this course")
        
        return self.repo.get_learners_for_course(course_id)
```

**Enforcement:** Hook `role-boundary-check` validates that role checks exist at both API and service layers.

**Rule:** NFR-04 — Authentication enforced at controller layer; learner/instructor/admin roles separated.

---

## Course State Machine Transitions

**Mistake:** Allowing invalid state transitions (e.g., DRAFT directly to UNPUBLISHED).

**Problem:**
```python
# ❌ WRONG
course.state = "UNPUBLISHED"  # No validation
```

**Solution:**
```python
# ✓ RIGHT
VALID_TRANSITIONS = {
    "DRAFT": ["PUBLISHED"],
    "PUBLISHED": ["UNPUBLISHED"],
    "UNPUBLISHED": ["ARCHIVED"],
    "ARCHIVED": []
}

def transition_state(course_id: str, new_state: str) -> None:
    course = self.repo.get(course_id)
    if new_state not in VALID_TRANSITIONS[course.state]:
        raise InvalidCourseStateException(
            f"Cannot transition from {course.state} to {new_state}"
        )
    course.state = new_state
    self.repo.update(course)
```

**Enforcement:** Hook `course-publish-gate` validates state transitions; tests (`test_course_state_machine.py`) verify all invalid transitions raise `InvalidCourseStateException`.

**Rule:** AC-08 — Course state machine is validated; invalid transitions rejected.

---

## Duplicate Enrollment Prevention

**Mistake:** No unique constraint on (learner_id, course_id) pair.

**Problem:**
```python
# ❌ WRONG
enrollment = Enrollment(learner_id=123, course_id=456)
db.insert(enrollment)
db.insert(enrollment)  # Duplicate allowed
```

**Solution:**
```python
# ✓ RIGHT
# Database constraint:
# CREATE UNIQUE INDEX idx_learner_course ON enrollments(learner_id, course_id)

# Service validation:
def enroll_learner(learner_id: str, course_id: str) -> None:
    existing = self.repo.find_enrollment(learner_id, course_id)
    if existing:
        raise DuplicateEnrollmentException(
            f"Learner {learner_id} already enrolled in course {course_id}"
        )
    enrollment = Enrollment(learner_id=learner_id, course_id=course_id)
    self.repo.insert(enrollment)
```

**Enforcement:** Hook `enrollment-deduper` verifies unique constraint exists; tests verify duplicate attempts raise `DuplicateEnrollmentException`.

**Rule:** AC-01 — One enrollment per learner-course pair; duplicates rejected.

---

## Database Migration Append-Only

**Mistake:** Rollback migrations or destructive ALTER statements.

**Problem:**
```python
# ❌ WRONG
def downgrade():  # Rollbacks not allowed in capstone
    op.drop_table("quiz_attempts")
```

**Solution:**
```python
# ✓ RIGHT
def upgrade():
    op.create_table("quiz_attempts", ...)

def downgrade():
    pass  # Or remove downgrade entirely
```

**Enforcement:** Hook `append-only-migration-check` scans migrations for `downgrade()` with non-empty implementation.

**Rule:** NFR-05 — Database migrations are append-only; no rollbacks.

---

## Structured Logging

**Mistake:** Unstructured log strings without correlation IDs.

**Problem:**
```python
# ❌ WRONG
logger.info(f"Quiz attempt: learner_id={learner_id}, score={score}")
# Hard to parse, no correlation
```

**Solution:**
```python
# ✓ RIGHT
import json
import logging

logger.info(json.dumps({
    "event": "quiz_attempt",
    "learner_id": learner_id,
    "score": score,
    "timestamp": datetime.now().isoformat(),
    "correlation_id": request.headers.get("X-Correlation-ID")
}))
```

**Enforcement:** Logs must be parseable JSON; correlation IDs required in tests.

**Rule:** NFR-06 — Structured JSON logs with request correlation IDs.

---

## Health Endpoint Latency

**Mistake:** Heavy processing in `/health` endpoint.

**Problem:**
```python
# ❌ WRONG
@app.get("/health")
def health():
    # This blocks if DB query is slow
    course_count = db.query(Course).count()
    return {"status": "healthy", "courses": course_count}
```

**Solution:**
```python
# ✓ RIGHT
@app.get("/health")
def health():
    # Minimal processing, no DB queries
    return {"status": "healthy", "version": "0.1.0"}
    # Should respond in < 1 second
```

**Enforcement:** Evaluator runs `/health` and measures latency; must respond within 1 second.

**Rule:** NFR-07 — Health endpoint responds within 1 second of startup.

---

## Architecture Layering

**Mistake:** API layer querying database directly; skipping service layer.

**Problem:**
```python
# ❌ WRONG
@app.get("/learner/{learner_id}/progress")
def get_progress(learner_id, user = Depends(get_current_user)):
    # API directly queries database
    progress = db.query(Progress).filter(Progress.learner_id == learner_id).first()
    return progress
```

**Solution:**
```python
# ✓ RIGHT
@app.get("/learner/{learner_id}/progress")
def get_progress(learner_id, user = Depends(get_current_user)):
    # API calls service layer
    return progress_service.get_learner_progress(learner_id, user.id)

# Service layer handles RBAC + business logic
class ProgressService:
    def get_learner_progress(self, learner_id: str, user_id: str) -> Dict:
        # Verify user is learner or instructor
        if user_id != learner_id and not self._is_instructor_for_learner(user_id, learner_id):
            raise PermissionError
        
        # Use repository
        return self.repo.get_progress(learner_id)
```

**Enforcement:** `import-linter check` validates one-way dependencies; architecture tests verify no API→DB skips.

**Rule:** NFR-08 — Architecture rules enforced; instructors cannot grade own course learners; learner cannot access other's progress.

---

## Testing AC Tags

**Mistake:** Tests not tagged with AC IDs; hard to trace coverage.

**Problem:**
```python
# ❌ WRONG
def test_learner_can_enroll():
    ...
```

**Solution:**
```python
# ✓ RIGHT
# tests/test_enrollment.py

# AC-01: Learner can register and enroll in any PUBLISHED course
def test_ac_01_learner_enroll_published_course():
    ...

def test_ac_01_learner_cannot_enroll_duplicate():
    ...

def test_ac_01_learner_cannot_enroll_draft_course():
    ...
```

**Enforcement:** Command `/check-ac` verifies every AC-NN has at least one passing test.

**Rule:** Every AC must have at least one automated test referencing its AC-NN identifier.

---

## Code Review Checklist

Before merging a feature:

- [ ] All tests passing (pytest, vitest, playwright)
- [ ] Coverage ≥ 80%
- [ ] Type-check passing (mypy, tsc)
- [ ] Linting passing (ruff, eslint)
- [ ] Architecture tests passing (import-linter)
- [ ] Security scan clean (no secrets, no vulnerabilities)
- [ ] AC tags in tests
- [ ] Commit messages conventional format (`feat:`, `fix:`, `test:`)
- [ ] No direct commits to `main` (PR only)
- [ ] TDD followed (test → code → refactor)

---

**These rules are enforced by hooks, skills, and CI. Violating them blocks commits, builds, or merges.**
