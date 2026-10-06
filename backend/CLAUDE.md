# LearnLab Backend — Module Guide

Python 3.12 + FastAPI + SQLAlchemy (async) + SQLite. See the [root CLAUDE.md](../CLAUDE.md) for project-wide rules, the capstone constraints, and the full command/agent/skill/hook directory — this file only covers what's specific to `backend/`.

## Layering (enforced by `tests/architecture/`, not just convention)

```
src/types/        — enums, dataclasses, domain errors (no dependencies on anything below)
src/config/       — settings, constants (depends only on types/)
src/repository/   — SQLAlchemy models + data access (depends on types/, config/)
src/service/      — business logic, RBAC, state machines (depends on repository/, types/, config/)
src/api/          — FastAPI routers, schemas, deps (depends on service/ only — NEVER repository/ directly)
src/main.py       — composition root; the ONLY file allowed to wire api+service+repository together
```

`tests/architecture/test_layers.py` fails the build if `api/` ever imports `repository/` directly, or if any layer imports "upward."

## Non-negotiable patterns (see `docs/knowledge-deposits.md` for the incidents that produced these rules)

- **Append-only tables** (`audit_logs`, `enrollments`, `lesson_completions`, `quiz_attempts`, `progress_snapshots`): repositories expose `.append()`/`.create()` only — never `.update()`/`.delete()`. Enforced by DB triggers (see any `migrations/versions/000*.py`) and `tests/architecture/test_no_mutable_audit_access.py` / `test_append_only_enrollment_progress.py`.
- **Idempotent-insert pattern**: when "insert, or return existing row on duplicate" is needed, use `async with self._session.begin_nested(): ...` (SAVEPOINT) around the insert, catch `IntegrityError`, re-query. **Never** call a full `session.rollback()` in this path — it expires every other loaded ORM object in the request and causes `MissingGreenlet` crashes far from the real cause. See `EnrollmentRepository.append()`, `LessonCompletionRepository.append()`, `QuizAttemptRepository.append()` for the canonical shape.
- **No bare `assert` for production invariants** — `assert` is stripped under `-O`/`PYTHONOPTIMIZE`. Raise an explicit `DomainError` subclass instead. This exact bug was found and fixed 3 separate times across 2 story groups before being written down — check `docs/knowledge-deposits.md` before repeating it a 4th time.
- **Deterministic arithmetic only** in the grading path (`quiz_attempt_service.py`) — integer floor division (`(correct * 100) // total`), never `round()` or float division.
- **RBAC checked at both layers**: `AuthorizationService` methods are called from the API router (fast-fail) *and* re-checked inside the service method (defense-in-depth, catches a future route that forgets the dependency).

## Running things

```bash
uv sync                                    # install deps (uv.lock is committed — don't regenerate carelessly)
uv run uvicorn src.main:app --reload       # dev server, :8000
uv run pytest -x -q                        # all tests
uv run pytest --cov=src --cov-report=html  # with coverage
uv run ruff check --fix .                  # lint
uv run mypy src --strict                   # types
uv run alembic upgrade head                # run migrations for real (tests bypass this via create_all() —
                                            # always sanity-check a real migration run before trusting one)
uv run python -m scripts.seed_admin        # bootstrap the first admin (ADMIN_EMAIL/ADMIN_NAME/ADMIN_PASSWORD env vars)
```

## Where things are

| What | Where |
|---|---|
| Domain rule / policy enforcement | `src/service/*.py` — course state machine, RBAC, quiz grading, audit |
| API contracts (source of truth for request/response shapes) | `../specs/design/api-contracts.md` |
| Data model | `../specs/design/data-models.md`, `src/repository/models.py` |
| Architecture tests | `tests/architecture/` |
| Known lessons / recurring mistakes | `../docs/knowledge-deposits.md` |
