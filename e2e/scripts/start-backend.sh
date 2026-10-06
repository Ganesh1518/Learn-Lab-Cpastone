#!/bin/bash
# Resets the e2e SQLite database, applies migrations, bootstraps the seed admin, then execs
# uvicorn — all as one sequential step tied to Playwright's webServer lifecycle. This avoids a
# race between a separate `globalSetup` DB reset and `webServer` already having opened a
# connection against the pre-reset file (observed as spurious "no such table" errors when the
# two were split into independent Playwright lifecycle hooks).
set -euo pipefail

cd "$(dirname "$0")/../../backend"

export DATABASE_URL="sqlite+aiosqlite:///./e2e_test.db"
rm -f e2e_test.db e2e_test.db-journal e2e_test.db-wal e2e_test.db-shm

uv run alembic upgrade head

ADMIN_PASSWORD="SeedAdmin123!" uv run python -m scripts.seed_admin \
  --email "e2e-seed-admin@learnlab.test" \
  --name "E2E Seed Admin"

exec uv run uvicorn src.main:app --port 8000
