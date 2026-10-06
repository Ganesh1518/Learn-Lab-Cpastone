---
name: quiz-grader
description: Deterministic quiz grading rules for LearnLab (AC-05, AC-06, NFR-01) — integer-only scoring and answer-key exposure limits. Read before touching any grading/scoring code.
---

# Quiz Grader Skill

## The scoring formula (and nothing else)

```python
score = (correct_count * 100) // total_questions
```

Integer floor division. Never `round()`, never `score / total * 100` with float division, never anything that could produce `66.666...` or `67`. `2/3 correct` must be exactly `66`.

**Why this is strict:** `specs/design/api-contracts.md`'s prose describes `round((correct/total)*100)`, but the BRD, the story's own AC text, and `docs/knowledge-deposits.md`'s "Quiz Grading Determinism" entry all specify truncating integer division — when a later, informal description and an earlier, explicit requirement disagree, the explicit requirement wins. Pin this with a test asserting the exact non-rounded value, not just "the score is roughly right."

## The answer-key exposure rule

`correct_answer` may be included in a response **only** for a question the learner actually submitted an answer for, **and** got wrong.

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

- Unanswered question → excluded (this is the exact case that leaked once in this project — a blank/garbage submission got the *entire* answer key back; see `docs/fix-loops/README.md` Fix Loop 5).
- Correctly-answered question → excluded (the learner's own correct choice already tells them the answer; echoing it back leaks unearned information about adjacent questions across a multi-attempt quiz).
- Incorrectly-answered question → included.

**Test this with a blank submission specifically**, not just a mixed one — `answers={}` must produce `correct_answers={}`, and this is the test most likely to be skipped because it looks like a degenerate/uninteresting case.

## Multi-attempt and idempotency

- Best score = `MAX(score)` across all of a learner's attempts for a quiz — computed by querying, not by updating a "best" field.
- A literal resubmission of the same `(quiz_id, learner_id, answers)` is idempotent (returns the existing attempt, doesn't create a duplicate) via a content-fingerprint `UNIQUE` constraint — see the `enrollment-deduper` skill's SAVEPOINT pattern, which this reuses exactly.
- A *different* answer set from the same learner is always a new attempt. Multi-attempt is a feature; don't let the idempotency mechanism accidentally suppress legitimate retries.
