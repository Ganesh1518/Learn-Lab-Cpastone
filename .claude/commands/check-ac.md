---
name: check-ac
description: Verify every AC-01 through AC-10 (and NFR-01 through NFR-08) has at least one tagged, passing test.
---

# /check-ac — Acceptance Criteria Test Coverage Check

When the user runs this command:

## Step 1 — Build the AC/NFR list

Read `specs/app_spec.md` and extract the full list: `AC-01` through `AC-10`, `NFR-01` through `NFR-08`.

## Step 2 — Grep for tagged tests

For each AC/NFR id, search for it (case-sensitive, both forms) across:

```bash
grep -rn "AC-01\|test_ac_01" backend/tests/ e2e/ 2>/dev/null
```

Repeat for every id (`AC-02` ... `AC-10`, `NFR-01` ... `NFR-08`). Record every matching file+line.

## Step 3 — Cross-check against the per-feature specs

For each AC, the matching `specs/{feature}_spec.md`'s "Acceptance Criteria → Implementation" table names the expected test file(s) directly — confirm the grep results actually include at least one of those named files, not just a coincidental text match somewhere unrelated (e.g. a comment mentioning "AC-01" in passing).

## Step 4 — Run what you found

For every AC with backend test matches, run:

```bash
cd backend && uv run pytest <matched test files> -v
```

For every AC with e2e matches:

```bash
npx playwright test <matched spec file> -g "<AC id>"
```

Report pass/fail per test, not just "a matching file exists."

## Step 5 — Report

Produce a table: AC/NFR id | test file(s) found | pass/fail | notes. Any AC/NFR with **zero** matches is a hard gap — call it out explicitly, don't silently omit it from the table. Any AC with a known, already-documented partial gap (check `claude-progress.txt`'s deferred-findings list first) should be reported as PARTIAL with the gap named, not PASS.

Never mark an AC covered based on a file existing with a plausible name — confirm the grep match and the test run both succeed.
