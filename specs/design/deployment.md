# LearnLab — Deployment Architecture

## 1. Environments

| Environment | Purpose | Database | Hosting |
|---|---|---|---|
| **dev** | Local development | SQLite file (`backend/dev.db`), reset freely | Developer machine — `uvicorn --reload` + Vite dev server |
| **ci** | Pull-request validation | Ephemeral SQLite (in-memory or tmp file, recreated per run) | GitHub Actions runner |
| **staging** | Pre-prod smoke test, demo environment for capstone evaluators | Postgres (containerized) | Docker Compose, single host |
| **prod** | Not required for this 20-hour capstone (no external users) — the harness's `/deploy` command targets Docker Compose as the ceiling for this engagement | Postgres (containerized) | Docker Compose, single host |

Given the capstone's scope (`learnlab-capstone-requirements.md`: "working local application with
seeded dummy data and README quick-start"), there is no managed cloud deployment requirement.
Staging and prod use the same Docker Compose topology; the distinction is which `.env` file is
loaded. Building a Kubernetes manifest or cloud IaC module here would be speculative for a
single-host, 20-hour deliverable — Docker Compose is the appropriate ceiling.

## 2. Containers (Docker Compose)

```
docker-compose.yml
├── db          — postgres:16-alpine, named volume for data, healthcheck (pg_isready)
├── backend     — built from backend/Dockerfile, depends_on: db (healthy), env from .env
├── frontend    — built from frontend/Dockerfile (multi-stage: vite build → nginx serve)
└── (no reverse proxy container — nginx in the frontend image serves static assets and
     proxies /api/* to the backend container by service name)
```

`backend/Dockerfile`: `python:3.12-slim` base → install deps via `uv`/`pip` → copy `src/` →
run Alembic migrations as an entrypoint step → `uvicorn src.main:app --host 0.0.0.0 --port 8000`.

`frontend/Dockerfile`: multi-stage — `node:20-alpine` builds the Vite production bundle, then
`nginx:alpine` serves `dist/` and proxies `/api` to `backend:8000`.

`init.sh` (repo root): runs `docker compose up --build`, waits on `db` healthcheck, then curls
`/health` until it returns `200` (bounding this to NFR-07's 1-second startup budget) before
printing the local URLs for the frontend and API.

## 3. CI/CD Pipeline (GitHub Actions)

`.github/workflows/ci.yml` — triggered on pull_request and push to any branch except `main`
(main is protected; PR-only merge rule from `learnlab-capstone-requirements.md` §AI-native
operating rules):

```
jobs:
  backend-test:
    - checkout
    - setup-python 3.12
    - install deps (uv sync / pip install -e .[dev])
    - run Alembic migrations against ephemeral SQLite
    - run import-linter (architecture tests, NFR-08)
    - run pytest --cov (unit + integration), fail if coverage < 80%
    - upload coverage artifact

  frontend-test:
    - checkout
    - setup-node 20
    - npm ci
    - npm run typecheck
    - npm run build

  e2e-test:
    - checkout
    - docker compose up -d (backend + db)
    - npm run build && serve frontend
    - npx playwright test (uses .mcp.json Playwright MCP config)
    - upload Playwright report + snapshot artifacts

  claude-code-review:
    - Claude Code Action (or evaluator agent invocation) reviews the diff against
      sprint-contracts/ and specs/stories/, posts PR comment with pass/fail per AC
```

All four jobs must pass before a PR can merge (branch protection rule on `main`), satisfying the
capstone's CI/CD rubric line ("Claude Code Action or equivalent integrated into CI workflow").

## 4. Infrastructure-as-Code Approach

Given the single-host Docker Compose ceiling (§1), "infrastructure as code" here means:
- `docker-compose.yml` is the complete infrastructure definition, version-controlled.
- `backend/migrations/` (Alembic) is the complete schema definition, version-controlled,
  applied automatically on container start — no manual `psql` steps.
- `.env.example` (both `backend/` and `frontend/`) documents every required environment variable;
  no variable is read in code without a corresponding example entry
  (`.claude/skills/architecture/SKILL.md` convention).

No Terraform/CloudFormation/Pulumi is introduced — there is no cloud account or managed resource
in scope to provision, and adding one would be unused scaffolding for this engagement.

## 5. Secrets Management

| Secret | Dev | CI | Staging/Prod |
|---|---|---|---|
| `JWT_SECRET` | `.env` (gitignored), placeholder value documented in `.env.example` | GitHub Actions encrypted secret | `.env` file on host, not committed, loaded by Docker Compose `env_file:` |
| `DATABASE_URL` | local SQLite path, no secret | points at ephemeral CI service container, no secret | Postgres credentials in host `.env`, injected via Compose `env_file:` |
| Claude Code / Agent SDK API key (for `scripts/` programmatic usage) | shell env var, never committed | GitHub Actions encrypted secret | not required at runtime (build-time/dev tooling only) |

Rules: no secret is ever committed to the repository (verified by a pre-commit/CI secret scan);
`.env` files are gitignored; `.env.example` contains only placeholder values
(`JWT_SECRET=change-me-in-production`, matching the existing convention in
`.claude/skills/architecture/SKILL.md`).

## 6. Rollback Procedure

Because migrations are append-only (NFR-05) and attempt/completion/audit tables are insert-only
(NFR-02), rollback is scoped to **code**, not **data**:

1. **Bad deploy detected** (health check failing, smoke test failing, or evaluator flags a
   regression): `docker compose down` the affected service, then `docker compose up -d` with the
   previous image tag (images are tagged by git SHA on every merge to `main`).
2. **No destructive data rollback.** Since no migration ever drops a column/table and no table
   supports UPDATE/DELETE, rolling back application code never requires rolling back the schema.
   A forward-only "fix migration" is written instead of a `downgrade()` if a schema correction is
   needed — consistent with the append-only migration discipline.
3. **PR revert as the standard rollback path**: `git revert <merge-commit>` opened as a new PR,
   goes through the same CI gates, merges normally. This matches the PR-only merge rule — there is
   no direct-push rollback to `main`.

## 7. Health & Observability

- `GET /health` — no DB dependency beyond a lightweight connectivity check; used by Docker
  Compose healthcheck and by `init.sh` (NFR-07).
- Structured JSON logs (NFR-06) go to stdout inside each container; Docker Compose's default
  `json-file` log driver is sufficient for this engagement's scale — no external log aggregator
  (e.g. ELK, Datadog) is introduced, since there is no multi-host deployment to aggregate across.
