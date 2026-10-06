# LearnLab Frontend — Module Guide

React 18 + Vite + TypeScript + Tailwind CSS. See the [root CLAUDE.md](../CLAUDE.md) for project-wide rules and the capstone constraints — this file only covers what's specific to `frontend/`.

## Structure

```
src/api/        — one file per backend resource (coursesApi.ts, quizzesApi.ts, ...), all going through
                  api/client.ts's apiFetch() — never call fetch()/localStorage directly from a page
src/contexts/   — AuthContext: decodes the JWT client-side for UI purposes ONLY (nav links, role-based
                  redirects). The backend is the real authorization boundary — never gate a real
                  operation on the decoded role alone.
src/components/ — shared UI primitives (components/ui/) and layout (components/layout/)
src/hooks/      — useAsync: shared loading/error/data state for on-mount fetches. Use it for any new
                  page that fetches on mount — don't hand-roll try/catch + 3 state variables again.
src/pages/      — one subfolder per feature area (instructor/, catalog/, quiz/, progress/, analytics/)
```

## Known patterns (see `docs/knowledge-deposits.md` for the incident this came from)

- **Post-login redirect**: `LoginPage.tsx` has two redirect decision points (an immediate one for "return to the page I was bounced from," and a `useEffect` for "send me to my role's home page"). They're coordinated by a code comment, not a single owned policy — read both before touching either. A stale-closure race here once sent every login to the wrong page; see Fix Loop 7 in `../docs/fix-loops/README.md`.
- **Error states are mandatory on data-load fetches** — every on-mount GET must use `useAsync` (or an equivalent real `.catch`) so a failed request shows an `Alert`, not an infinite `Spinner`.
- **Known, accepted gaps** (see `../claude-progress.txt` for full detail, not re-litigated here): `InstructorCoursesPage`'s `useAsync` has an empty deps array (stale list across an account switch in the same tab — client-side display only); `CatalogPage` wasn't migrated to `useAsync`; a few `.catch(() => null)` call sites swallow all errors rather than just 404s. These are deferred, documented, non-blocking.

## Running things

```bash
npm ci              # install (package-lock.json is committed)
npm run dev          # dev server, :3000
npm run build        # production build (tsc -b && vite build)
npm run lint         # eslint
npm run typecheck    # tsc -b only
```

## Where things are

| What | Where |
|---|---|
| API contracts (source of truth for what each endpoint returns) | `../specs/design/api-contracts.md` |
| UI reference (validated mockups this app was built from) | `../specs/design/mockups/*.html` |
| E2E tests exercising these pages | `../e2e/*.spec.ts` |
