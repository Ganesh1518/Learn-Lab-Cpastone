---
name: audit-roles
description: Verify learner/instructor/admin role boundaries are actually enforced server-side across every API route, not just gated client-side.
---

# /audit-roles — Role Boundary Audit

When the user runs this command:

## Step 1 — Enumerate every route

```bash
grep -rn "@router\.\(get\|post\|patch\|put\|delete\)" backend/src/api/routers/*.py
```

For each route found, read its handler signature and identify the auth dependency used: `CurrentUser`, `AdminUser`, `OptionalUser`, or none.

## Step 2 — Flag anything with no auth dependency

Any route handler with no `CurrentUser`/`AdminUser`/`OptionalUser`/`actor: AuthenticatedActor` parameter is a hard finding — report it immediately, don't wait for the full audit to finish. (`.claude/hooks/role-boundary-check.js` blocks this at write-time going forward, but this command should also catch anything that predates the hook.)

## Step 3 — For every route WITH an auth dependency, confirm the role check matches intent

Read the handler body and the service method it calls. For each, determine which of these patterns is used and whether it's the *correct* one for that operation:

| Pattern | Meaning | Where it should be used |
|---|---|---|
| `require_role(ADMIN)` | Admin only, no exceptions | Course unpublish/archive, user role changes, system-wide analytics |
| `require_strict_owner(actor, owner_id)` | Resource owner only, admin does NOT bypass | Course publish, course/module/lesson authoring, instructor course-level analytics |
| `require_self_or_admin(actor, resource_owner_id)` | Resource owner OR admin | Viewing (not mutating) a learner's own data, viewing a draft course's detail |
| none / `OptionalUser` | Public, but may differ by auth state | Public catalog browse, published-course quiz questions |

Flag any route where the pattern used looks mismatched against the operation's sensitivity — e.g. a mutation using `require_self_or_admin` when it should be `require_strict_owner`, or an admin-sensitive read using no check at all.

## Step 4 — Spot-check cross-tenant isolation with real requests

Pick at least 3 routes that should enforce ownership (e.g. `GET /api/courses/{id}/analytics`, `GET /api/learners/{id}/progress`, `GET /api/quizzes/{id}/attempts`) and actually issue requests as a *different* user than the resource owner — confirm a real 403, not just that the code looks right. Reuse `backend/tests/integration/` fixtures or `e2e/fixtures/api.ts` helpers for this rather than crafting raw requests from scratch.

## Step 5 — Report

Table: route | auth pattern used | correct? | cross-tenant test exists? (Y/N) | evidence. Call out explicitly which routes have no cross-tenant test — per `claude-progress.txt`, at least two are currently known-missing (learner-vs-learner progress IDOR, non-admin on system-wide analytics) and should show up here as FAIL/gap, not be silently passed over.
