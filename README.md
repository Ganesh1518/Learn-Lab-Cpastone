# LearnLab — Lightweight Learning Management System

A lightweight, AI-native Learning Management System for EdTech featuring instructor course authoring, learner enrollment and progress tracking, and admin catalog management.

**Business Case:** BC-AINE-011 (AI-Native Engineer Capstone)

---

## Quick Start

### Prerequisites
- Python 3.12+
- Node.js 18+
- `uv` package manager (`pip install uv`)

### Installation & Startup

```bash
# Install dependencies and run tests
./init.sh
```

**Option A — one command (recommended):**
```bash
./dev.sh
```
Starts both servers, waits for health checks, and opens http://localhost:3000 in your browser. Press `Ctrl+C` to stop both.

**Option B — manual, two terminals:**
```bash
# Terminal 1 — backend
cd backend
uv run uvicorn src.main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm run dev

# Open browser
open http://localhost:3000
```

### Bootstrapping the first admin account

A fresh database has no users, and creating an INSTRUCTOR/ADMIN normally requires an
already-authenticated admin. Run this once, from `backend/`, to create the first admin account
directly against the database — it refuses to run if any user already exists:

```bash
cd backend
ADMIN_PASSWORD=<password> uv run python -m scripts.seed_admin --email admin@example.com --name "Admin"
```

(`ADMIN_PASSWORD` must be an environment variable, not a `--password` flag, so it never ends up in shell history or a `ps` listing.)

### Local URLs
- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs

---

## Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 18 + Vite + TypeScript + Tailwind CSS |
| **Backend** | Python 3.12 + FastAPI + SQLite |
| **Testing** | pytest (Python) + Vitest (React) + Playwright (E2E) |
| **CI/CD** | GitLab CI |
| **Architecture** | Strict layered (Domain → Config → Repo → Service → API → UI) |

---

## Project Structure

```
LearnLab/
├── backend/                   # Python + FastAPI
│   ├── src/
│   │   ├── domain/            # Types, enums
│   │   ├── config/            # Constants, validation
│   │   ├── repositories/      # SQLite queries
│   │   ├── services/          # Business logic
│   │   └── api/               # FastAPI routes
│   └── tests/                 # pytest (≥20 tests)
├── frontend/                  # React + Vite
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── types/
│   └── tests/                 # Vitest
├── e2e/                       # Playwright tests
├── specs/
│   ├── app_spec.md           # AC-01 through AC-10
│   ├── brd/                  # Business requirements
│   ├── stories/              # Feature stories
│   └── design/               # Mockups, schemas
├── docs/
│   ├── business-case.md      # Problem, users, domain rules
│   ├── architecture.md       # System design
│   ├── tdd.md               # Red-green-refactor examples
│   └── knowledge-deposits.md # Learned rules
├── .claude/                  # Harness Engine
├── CLAUDE.md                 # Development guide
├── AGENTS.md                 # Agent directory
├── project-manifest.json     # Configuration
└── .gitlab-ci.yml           # CI pipeline
```

---

## Key Features

### Learner Features
- Register and enroll in published courses
- Browse course catalog by category and difficulty
- Mark lessons complete and track progress (0–100%)
- Attempt quizzes multiple times; best score retained
- View enrolled courses and progress dashboard

### Instructor Features
- Create courses with modules and lessons
- Publish courses (DRAFT → PUBLISHED)
- View enrolled learner progress (by progress bands)
- Manage quiz questions (MCQ, TRUE/FALSE)

### Admin Features
- Manage course catalog (publish, unpublish, archive)
- View system-wide enrollment and engagement analytics
- Approve course publications
- Monitor learner progress across all courses

---

## Acceptance Criteria (AC-01 through AC-10)

| ID | Criterion |
|----|-----------|
| **AC-01** | Learner can register and enroll in published courses; one enrollment per learner-course pair |
| **AC-02** | Instructor can create courses with title, description, category, difficulty; courses start in DRAFT |
| **AC-03** | Instructor can add modules and lessons to draft courses |
| **AC-04** | Admin can publish (DRAFT→PUBLISHED) or unpublish (PUBLISHED→UNPUBLISHED); learners see only PUBLISHED |
| **AC-05** | Quiz supports MCQ and TRUE/FALSE; deterministic integer percentage grading |
| **AC-06** | Learner can attempt quizzes multiple times; best score recorded; all attempts immutable |
| **AC-07** | Learner can mark lessons complete; progress = completed_lessons / total_lessons |
| **AC-08** | Course state machine (DRAFT→PUBLISHED→UNPUBLISHED→ARCHIVED); invalid transitions rejected |
| **AC-09** | Instructor can view learner progress aggregated by course using progress bands (0–25%, 25–50%, 50–75%, 75–100%) |
| **AC-10** | Admin can manage catalog, publish courses, and monitor enrollment analytics |

---

## Non-Functional Requirements

| ID | Requirement |
|----|-------------|
| **NFR-01** | Quiz scores are deterministic integers; no floating-point |
| **NFR-02** | Quiz attempts, lesson completions, enrollments are append-only |
| **NFR-03** | Learner PII never logged in plaintext |
| **NFR-04** | Auth enforced at controller layer; learner/instructor/admin roles separated |
| **NFR-05** | Database migrations are append-only |
| **NFR-06** | Structured JSON logs with correlation IDs |
| **NFR-07** | Health endpoint responds within 1 second of startup |
| **NFR-08** | Architecture rules enforced (layering, RBAC, state machine, immutability) |

---

## Development Workflow

### TDD (Test-Driven Development)
1. Write failing test (RED)
2. Implement feature (GREEN)
3. Refactor for clarity (REFACTOR)

See `docs/tdd.md` for detailed examples.

### Running Tests

**Backend:**
```bash
cd backend
uv run pytest -xvs                    # Run all tests
uv run pytest -k "quiz"               # Filter by name
uv run pytest --cov=src --cov-report=html  # Coverage report
uv run import-linter check            # Architecture tests
```

**Frontend:**
```bash
cd frontend
npm test                              # Run all tests
npm test -- --coverage               # Coverage report
```

**E2E:**
```bash
cd e2e
npx playwright test                   # Run all
npx playwright test -g quiz          # Filter
npx playwright test --ui             # Interactive
```

---

## CI/CD Pipeline

GitLab CI runs automatically on every push:

1. **Lint** — `ruff check` (Python), `eslint` (TypeScript)
2. **Type-check** — `mypy` (Python), `tsc` (TypeScript)
3. **Test** — `pytest` + coverage (Python), `vitest` (React)
4. **Architecture** — `import-linter` validates layering
5. **Build** — Docker images (optional)
6. **Security** — Secret detection

**Merge requirements:**
- All tests pass
- Coverage ≥ 80%
- Architecture tests pass
- No merge commits to `main` (rebase only)

---

## Harness Commands

The Claude Harness Engine provides slash commands for autonomous feature generation:

| Command | Purpose |
|---------|---------|
| `/brd` | Socratic interview → Business Requirements Document |
| `/spec` | BRD → story decomposition + features.json |
| `/design` | Architecture + schemas + mockups + API contracts |
| `/build` | Full pipeline: brd → spec → design → implement → test → evaluate |
| `/implement` | Code generation with agent teams |
| `/evaluate` | Run app, verify sprint contracts & AC |
| `/review` | Security review + evaluator improvement suggestions |
| `/auto` | Autonomous ratcheting loop (iterative quality improvement) |

**Project commands:**
| Command | Purpose |
|---------|---------|
| `/check-ac` | Verify all AC-01 through AC-10 have tests |
| `/validate-course-state` | Validate course state machine transitions |
| `/audit-roles` | Verify learner/instructor/admin role boundaries |
| `/capstone-audit` | Run complete LearnLab rubric audit |

---

## Architecture

LearnLab follows strict **layered architecture**:

```
┌─────────────────────────────────────┐
│    Presentation (React + TypeScript) │
└──────────────────┬──────────────────┘
                   │
┌──────────────────▼──────────────────┐
│  API Layer (FastAPI Routes + Auth)  │
└──────────────────┬──────────────────┘
                   │
┌──────────────────▼──────────────────┐
│   Service Layer (Business Logic)    │
│  - Quiz Grading                     │
│  - Progress Tracking                │
│  - State Machine Validation         │
│  - RBAC Enforcement                 │
└──────────────────┬──────────────────┘
                   │
┌──────────────────▼──────────────────┐
│ Repository Layer (SQLite Queries)   │
│  - Append-only inserts              │
│  - Immutable audit trails           │
└──────────────────┬──────────────────┘
                   │
┌──────────────────▼──────────────────┐
│  Config & Domain Types (Shared)     │
│  - Enums, dataclasses, constants    │
└─────────────────────────────────────┘
```

**One-way dependency enforcement:** Config ← Repo ← Service ← API ← UI

---

## Capstone Rubric & Submission

This project is evaluated on:

- **40 marks:** Claude Code specs (CLAUDE.md, AGENTS.md, custom agents/skills/hooks)
- **20 marks:** Business understanding (business-case.md, domain validators)
- **8 marks:** Architectural discipline (architecture tests, layering)
- **26 marks:** Technical implementation (3000+ lines code, 20+ unit tests, AC-tagged)
- **6 marks:** CI/CD (GitLab CI, 3+ PR merges to main)

Evidence is recorded in:
- `docs/` — business case, architecture, TDD examples
- `specs/` — AC specification with test locations
- `.claude/` — agent/skill/hook/command definitions
- Git history — agent logs, PR reviews, commit messages

**Submission requirement:** Push to `main` with all AC passing, coverage ≥ 80%, and ≥ 3 PR-driven merges.

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Tests fail on save | Check type errors: `mypy src/` (Python) or `npm run typecheck` (React) |
| Coverage < 80% | Add tests; run `pytest --cov` to identify gaps |
| Init.sh fails | Ensure Python 3.12+ and Node.js 18+ installed; run `uv sync` and `npm ci` |
| Health check fails | Check backend is running: `curl http://localhost:8000/health` |

---

## Contributing

1. Create a feature branch: `git checkout -b feat/story-name`
2. Write tests first (TDD)
3. Implement feature
4. Push to GitLab: `git push origin feat/story-name`
5. Create MR; CI will run tests
6. Once approved, rebase and merge to `main`

See CLAUDE.md and docs/tdd.md for detailed development guide.

---

## Authors

- **Generator:** Claude Code agents (AI-native implementation)
- **Substrate:** Learner (specifications, CLAUDE.md, CI/CD, agent/skill definitions)

**Last Updated:** 2026-10-05
# Learn-Lab-Cpastone
