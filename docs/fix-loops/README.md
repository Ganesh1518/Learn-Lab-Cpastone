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

- [Fix Loop 1 — E1-S2: Login rate-limiter TOCTOU race](#fix-loop-1--e1-s2-login-rate-limiter-toctou-race)
- [Fix Loop 2 — E1-S2: Login rate-limiter memory leak](#fix-loop-2--e1-s2-login-rate-limiter-memory-leak)
- [Fix Loop 3 — Group B/D: Bare `assert` anti-pattern](#fix-loop-3--group-bd-bare-assert-anti-pattern)
- [Fix Loop 4 — Group C/D: Idempotent-insert `MissingGreenlet` crash](#fix-loop-4--group-cd-idempotent-insert-missinggreenlet-crash)
- [Fix Loop 5 — E4-S2: Quiz answer-key leak](#fix-loop-5--e4-s2-quiz-answer-key-leak)
- [Fix Loop 6 — Infrastructure: Alembic/SQLite migration crash](#fix-loop-6--infrastructure-alembicsqlite-migration-crash)
- [Fix Loop 7 — Frontend: post-login redirect race](#fix-loop-7--frontend-post-login-redirect-race)

---

## Fix Loop 1 — E1-S2: Login rate-limiter TOCTOU race

**Date:** 2026-10-05
**Story:** E1-S2 (Login), round 2 of security review
**Iteration:** 1 of 1 (fixed on first attempt)

### Problem
Security review of the round-1 rate-limiter fix found it was bypassable: `check()` and `record_failure()` were two separate calls straddling an `await self._user_repository.get_by_email(...)`. Concurrent requests for the same (email, IP) could all pass `check()` before any of them reached `record_failure()`, defeating the 5-attempts/15-min limit entirely via a burst of parallel requests.

### Analysis
asyncio tasks only interleave at `await` points. The original code checked the counter, then awaited a DB call, then recorded the failure — leaving a window where N concurrent coroutines could all read the stale (pre-burst) counter value.

### Fix Applied
Merged `check()` and `record_failure()` into one synchronous `check_and_reserve()` method called *before* the yielding await in `login()`:
```python
def check_and_reserve(self, email: str, ip_address: str) -> None:
    key = (email, ip_address)
    attempts = self._prune(key)
    if len(attempts) >= self._max_attempts:
        raise RateLimitedException()
    self._failed_attempts[key] = [*attempts, datetime.now(UTC)]
```
A synchronous method body cannot be preempted mid-execution, so the check-and-reserve is atomic with respect to concurrent requests — no lock needed.

### Result
✓ PASS — A dedicated concurrency test (`asyncio.gather` over 10 parallel attempts, using a repository double with a genuine `await asyncio.sleep(0)` yield) confirmed the race reproduced 10/10 bypasses on the old code and 0/10 on the fix. 67/67 tests passed, no regressions.

### Commit
`feat(AC-01,AC-02,AC-03,NFR-02,NFR-03,NFR-04,NFR-05): Group A foundations` (round-2 amendment, same commit)

---

## Fix Loop 2 — E1-S2: Login rate-limiter memory leak

**Date:** 2026-10-05
**Story:** E1-S2 (Login), round 2 of security review (same pass as Fix Loop 1)
**Iteration:** 1 of 1

### Problem
`_prune()` wrote `self._failed_attempts[key] = attempts` even when `attempts` was empty, so an (email, IP) pair that failed once and never retried stayed in the dict forever — unbounded growth, and a memory-exhaustion vector via many distinct fake emails.

### Analysis
The prune logic removed expired timestamps from the list but never removed the now-empty list itself from the dict.

### Fix Applied
```python
def _prune(self, key: tuple[str, str]) -> list[datetime]:
    cutoff = datetime.now(UTC) - self._window
    attempts = [t for t in self._failed_attempts.get(key, []) if t > cutoff]
    if attempts:
        self._failed_attempts[key] = attempts
    else:
        self._failed_attempts.pop(key, None)
    return attempts
```

### Result
✓ PASS — dedicated test proving stale keys are removed after pruning; 5/15-min limit behavior unchanged.

### Commit
Same as Fix Loop 1.

---

## Fix Loop 3 — Group B/D: Bare `assert` anti-pattern

**Date:** 2026-10-05–06
**Story:** Group B (`course_state_service.py`, `quiz_service.py` ×2)
**Iteration:** recurred 3 times across 2 story groups

### Problem
Clean-code review found `assert updated is not None` (and two siblings) guarding a production invariant. `assert` is stripped entirely under `-O`/`PYTHONOPTIMIZE` — if the invariant were ever actually violated, the code would silently continue with `None` wrapped in a success-shaped result instead of failing loudly.

### Analysis
This exact pattern had already been found and fixed once in Group A's `auth_service.py`. It reappeared in Group B's new code because that lesson wasn't yet encoded anywhere a new generator pass would see it — only buried in review history. One instance even had a comment incorrectly claiming to "mirror the auth_service.py pattern," which was true of the already-fixed version, not the current one.

### Fix Applied
Replaced each bare `assert` with an explicit `raise <SpecificNotFoundException>()`, reusing the project's existing `DomainError` subclass pattern, plus a focused unit test simulating the invariant violation via a repository test-double.

### Result
✓ PASS — 120/120 then 230/230 tests (across the two rounds this recurred), zero regressions. Documented as a named, explicit lesson in `docs/knowledge-deposits.md` ("Bare `assert` for Production Invariants — Recurring Across Story Groups") specifically so a future generator pass has an explicit rule to check, not just review history to rediscover.

### Commit
`feat(AC-02,AC-03,AC-04,AC-05,AC-08): Group B` and `feat(AC-05,AC-06,AC-09,AC-10): Group D`

---

## Fix Loop 4 — Group C/D: Idempotent-insert `MissingGreenlet` crash

**Date:** 2026-10-05–06
**Story:** Group C (`LessonCompletionRepository`), recurred in Group D (`QuizAttemptRepository`)

### Problem
The idempotent-append pattern ("insert, or return the existing row if a unique constraint already caught a duplicate") initially caught the `IntegrityError` and called a full `session.rollback()`. That expired every ORM object already loaded elsewhere in the request — the next access to an expired attribute raised `MissingGreenlet` instead of lazy-loading cleanly, a confusing failure far from its real cause.

### Analysis
`AsyncSession.rollback()` rolls back and expires the *entire* session's identity map, not just the failed statement.

### Fix Applied
```python
try:
    async with self._session.begin_nested():  # SAVEPOINT, not the whole transaction
        self._session.add(completion)
        await self._session.flush()
except IntegrityError:
    existing = await self._get_by_learner_and_lesson(...)
    if existing is None:
        raise  # genuine invariant violation — fail loudly, don't swallow
    return existing, False
```
`begin_nested()` opens a SAVEPOINT; only the failed insert unwinds, not the session's already-loaded state.

### Result
✓ PASS. Documented in `docs/knowledge-deposits.md` before Group D started, explicitly flagging that quiz-attempt idempotency would likely need the same shape — Group D's generator cited that entry directly in its own code comments when implementing the identical pattern for `QuizAttemptRepository`, confirming the knowledge-deposit loop actually works across passes.

### Commit
`feat(AC-01,AC-07): Group C` and `feat(AC-05,AC-06,AC-09,AC-10): Group D`

---

## Fix Loop 5 — E4-S2: Quiz answer-key leak

**Date:** 2026-10-06
**Story:** E4-S2 (Quiz submission/grading), round 1 of security review
**Iteration:** 1 of 1 (BLOCK-severity, fixed same pass)

### Problem
`submit_attempt`'s grading loop recorded every question's `correct_answer` into the response unconditionally, regardless of whether the learner answered it, answered it correctly, or left it blank. A learner could submit a blank/garbage attempt and receive the complete answer key, via both the submission response and the attempt-retrieval endpoint.

### Analysis
The loop incrementing `correct_count` and the loop populating `correct_answers` were the same loop, and the second assignment had no conditional guard — it ran every iteration.

### Fix Applied
```python
def _wrong_answer_corrections(questions, answers) -> dict[str, str]:
    corrections = {}
    for question in questions:
        question_id = str(question.id)
        submitted = answers.get(question_id)
        if submitted is not None and not _is_correct(question, submitted):
            corrections[question_id] = question.correct_answer
    return corrections
```
Only questions the learner actually answered *and* got wrong are ever revealed.

### Result
✓ PASS — traced by hand for the blank-submission case (`answers={}` → `{}`), 4 new regression tests added (blank submission, correctly-answered question not echoed, mixed submission only reveals the wrong one, unit-level full-key-never-returned check), independently re-verified by a second security pass that grepped the whole codebase for any other `correct_answer` exposure path. 214/214 tests passed.

### Commit
`feat(AC-05,AC-06,AC-09,AC-10): Group D` (round-2 amendment, same commit)

---

## Fix Loop 6 — Infrastructure: Alembic/SQLite migration crash

**Date:** 2026-10-06
**Story:** Discovered while building the real frontend (Group E), not assigned to any single AC

### Problem
`alembic upgrade head` crashed on a genuinely fresh SQLite database: `NotImplementedError: No support for ALTER of constraints in SQLite dialect.` Migrations 0004–0008 defined `UniqueConstraint`s via a separate `create_unique_constraint` ALTER statement after `create_table`, which SQLite's Alembic dialect cannot do at all. This had never been caught because the entire test suite bypassed Alembic via `Base.metadata.create_all()` directly.

### Analysis
A real deployment running `./init.sh` for the first time would have crashed on this exact step — a genuine, pre-existing deployment blocker that 4 full story groups of review never exercised the real migration path.

### Fix Applied
Inlined each `UniqueConstraint` directly into `create_table()`'s arguments instead of a separate ALTER — emits zero ALTER statements, matches the ORM model definitions exactly.

### Result
✓ PASS — verified by actually running `alembic upgrade head` against a brand-new `/tmp` SQLite file (not the test suite's bypass), confirmed via `sqlite_master` schema inspection that every constraint and trigger exists correctly. Added `tests/migrations/test_alembic_upgrade.py` as a permanent regression test, since the existing fixtures would never catch this class of bug again.

### Commit
`fix: close 4 backend gaps found while building the frontend`

---

## Fix Loop 7 — Frontend: post-login redirect race

**Date:** 2026-10-06
**Story:** Discovered by the Playwright E2E suite (3 tests failing)

### Problem
Every login landed on `/catalog` regardless of role. `LoginPage.tsx`'s `handleSubmit` called `navigate(from ?? "/", {replace:true})` immediately after `login()` resolved; `user` in that closure was still stale (React hadn't re-rendered), so this won the race against the role-aware `useEffect` below it every time, and `"/"` redirects to `/catalog` via the index route.

### Analysis
Confirmed 100% reproducible (not flaky) by tracing the actual `framenavigated` sequence: `/login → / → /catalog`, stopping there before the effect ever got a chance to redirect based on the now-current `user`.

### Fix Applied
Only call `navigate(from, {replace:true})` in `handleSubmit` when `from` is actually set (i.e. the user was bounced here by `ProtectedRoute`); otherwise let the existing `user`-dependent `useEffect` send them to their role's home page.

### Result
✓ PASS — 3-line fix. All 3 previously-failing redirect tests (AC-NFR-04-01/02/03) now pass. 230/230 backend tests unaffected (frontend-only change), `npm run build`/`lint` clean. Reviewed (security + clean-code, both CLEAR).

### Commit
`test(e2e): real Playwright browser E2E suite covering AC-01 through AC-10`

---

## Ratchet Memory

The harness learns from failures via `learned-rules.md`. Each fix loop contributes:
- Rules to enforce (encoded as hooks, skills, tests)
- Patterns to avoid (documented in knowledge-deposits.md)
- Common bugs (tagged in issue tracker)

**See docs/knowledge-deposits.md for accumulated lessons.**
