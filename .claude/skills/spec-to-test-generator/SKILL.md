---
name: spec-to-test-generator
description: How to turn a LearnLab AC/NFR into a concrete, correctly-tagged test. Read before writing a test for a new or existing acceptance criterion.
---

# Spec-to-Test Generator Skill

## Where the AC text actually lives

1. `specs/app_spec.md` — the full AC-01 through AC-10 and NFR-01 through NFR-08 list, each with a `**Test Location:**` line pointing at the expected test file/function.
2. The per-feature spec (`specs/{course-authoring,catalog,enrollment,quiz-engine,progress-tracker,instructor-workbench}_spec.md`) — adds the actual implementation file paths and known gaps for that AC, cross-referenced to `app_spec.md`.
3. `specs/stories/{epic}-{story}.md` (e.g. `E4-S2.md`) — the original story-level AC list with 6+ testable criteria each, from the `/spec` phase.

Read all three before writing a test — `app_spec.md` tells you *what*, the feature spec tells you *where it's implemented and what's already known to be missing*, the story file tells you the original acceptance-criteria granularity.

## Tagging convention

Every test function name should make its AC traceable without opening the file:

```python
def test_ac_01_learner_enroll_published_course(): ...
def test_ac_01_learner_cannot_enroll_duplicate(): ...
def test_ac_06_wrong_answer_is_revealed_after_submission(): ...  # not test_submission_1
```

`/check-ac` (see `.claude/commands/check-ac.md`) greps for this `test_ac_NN_` / `AC-NN` pattern across `backend/tests/` and `e2e/` to verify every AC has coverage — an untagged test is invisible to that check even if it's testing the right thing.

## Writing the test itself: TDD, not test-after

1. Write the test first, watch it fail for the right reason (not an import error or a typo).
2. Implement the minimum to pass.
3. Refactor.
4. If the AC describes a concurrency/race requirement (enrollment dedup, rate limiting, idempotent submission), a sequential test is not sufficient — see the `enrollment-deduper` skill for why, and write a genuine `asyncio.gather`-based test with a yielding test double.
5. If the AC describes a security boundary (RBAC, IDOR, answer-key exposure), write the *negative* case explicitly — "a learner cannot read another learner's X" needs its own test, not just "a learner can read their own X." Several such negative-path tests are still missing in this project (see `claude-progress.txt`'s deferred-findings list) precisely because this step was skipped.

## Before considering a new AC "done"

- [ ] Test function name is tagged with the AC-NN (or NFR-NN) it covers.
- [ ] `uv run pytest -k "ac_NN"` (or the equivalent grep) actually finds and runs it.
- [ ] If the AC has a negative/error path in its spec text, that path has its own test — not just the happy path.
- [ ] `/check-ac` passes for this AC.
