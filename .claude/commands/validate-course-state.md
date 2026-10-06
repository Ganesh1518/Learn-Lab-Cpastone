---
name: validate-course-state
description: Run the state-machine-validator-agent's full checklist against the current codebase and report PASS/FAIL per check.
---

# /validate-course-state — Course Lifecycle State Machine Audit

When the user runs this command, invoke the `state-machine-validator-agent` (`.claude/agents/state-machine-validator-agent.md`) with the following scope, and report its findings directly — do not summarize away any FAIL.

## Checks to run (verbatim from the agent's own checklist)

1. **Transition table completeness** — read `backend/src/service/course_state_service.py`, write out the actual transition matrix implemented, and confirm it matches exactly: `DRAFT→PUBLISHED`, `PUBLISHED→UNPUBLISHED`, `UNPUBLISHED→ARCHIVED`, nothing else allowed.
2. **No bypass path** — `grep -rn "\.state\s*=" backend/src/ | grep -v course_state_service.py | grep -v /tests/` and manually inspect every hit for whether it's actually a `Course.state` assignment (not some unrelated `.state` attribute on a different class).
3. **Role split enforced both directions** — find and read the actual authorization calls for each transition; confirm publish uses `require_strict_owner` (not `require_self_or_admin`) and unpublish/archive use `require_role(ADMIN)` (not an owner check).
4. **Publish-readiness guard, both halves** — confirm there is a passing test for (a) zero modules and (b) a module with zero lessons, as two separate test cases, not just one.
5. **Audit trail on every transition** — confirm `AuditService` (or equivalent) is called on every transition code path, not just some.

## Report format

PASS/FAIL per check, with the specific file/line evidence inspected for each — never PASS a check because a file or function exists with a plausible name.

## If any check is FAIL

Do not fix it as part of running this command — report it, and ask the user whether to dispatch `course-publisher-agent` to fix it. This command is a verification gate, not a remediation action.
