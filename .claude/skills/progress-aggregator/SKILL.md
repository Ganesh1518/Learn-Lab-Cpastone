---
name: progress-aggregator
description: Progress calculation and band-aggregation rules for LearnLab (AC-07, AC-09) — pre-computed snapshots, integer percentages, server-side banding. Read before touching progress or analytics code.
---

# Progress Aggregator Skill

## Snapshots, not live recalculation

Progress is written as a new `progress_snapshot` row every time a learner completes a lesson. Reading "current progress" means reading the **latest** snapshot for that enrollment — never summing historical completion records on every request. This is both a correctness rule (snapshots are append-only audit evidence) and a performance one (the BRD specifies <2s instructor-dashboard / <3s admin-analytics response times, which a per-request full recalculation would blow past as enrollment counts grow).

## The formula

```python
progress_percentage = (completed_lessons * 100) // total_lessons
```

Same integer-only determinism rule as quiz grading (see the `quiz-grader` skill) — no floats anywhere in this calculation.

## Progress bands

Computed server-side from the percentage, always one of exactly four buckets:

| Band | Range |
|---|---|
| `0-25` | 0% ≤ p < 25% |
| `25-50` | 25% ≤ p < 50% |
| `50-75` | 50% ≤ p < 75% |
| `75-100` | 75% ≤ p ≤ 100% |

Never let a client compute or supply a band — it's derived, not input.

## Aggregation without N+1

When aggregating progress across many learners (instructor course analytics, admin system-wide analytics), use a single query with a `MAX(snapshot_at)` subquery join per learner — see `ProgressSnapshotRepository.list_latest_percentages()` for the canonical pattern — never a loop that issues one query per enrollment. This was deliberately implemented this way from the start in Group D specifically to meet the BRD's response-time NFRs; don't regress it back to a loop for convenience.

## Known, deliberately-asymmetric authorization rule

Instructor course-level analytics require **strict ownership** — admin does **not** get a blanket bypass here (`require_strict_owner`, not `require_self_or_admin`), unlike most of the rest of the app where admin generally can view anything. The reasoning: a single learner's single attempt is one record; a whole course's aggregated analytics is every enrolled learner's data at once, treated as more sensitive. Don't "fix" this to match the usual admin-bypass pattern elsewhere — it's intentional, and there's a code comment explaining exactly this at the call site.
