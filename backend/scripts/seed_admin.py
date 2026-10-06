"""One-time bootstrap for the first admin account on a fresh deployment.

Problem: POST /auth/register always creates a LEARNER, and creating an INSTRUCTOR/ADMIN via
POST /admin/users requires an already-authenticated admin — a chicken-and-egg problem for a
brand new database. This script closes that gap: it refuses to run if ANY user already exists
(checked via UserRepository.count_by_role across every Role), so it can only ever create the
very first account. This is safe under the intended single-operator, sequential, manual-invocation
usage pattern; it is NOT protected against two concurrent invocations both racing past the
empty-database check before either commits (no transaction-level lock) — don't run this from
automation that could invoke it more than once concurrently against the same fresh database. No
HTTP endpoint is exposed for this — CLI/script-only, run directly against the deployment's
database.

Usage (from backend/) — ADMIN_PASSWORD must be set via environment variable, never as a CLI
flag, so it never appears in shell history or a `ps` listing:
    ADMIN_PASSWORD=<password> uv run python -m scripts.seed_admin \\
        --email admin@example.com --name "Admin"

Or set all three via environment variables (useful for non-interactive deploys):
    ADMIN_EMAIL=admin@example.com ADMIN_NAME="Admin" ADMIN_PASSWORD=<password> \\
        uv run python -m scripts.seed_admin

Reads DATABASE_URL/JWT_SECRET from the same .env the API server uses (src/config/settings.py).
"""

import argparse
import asyncio
import os
import sys
import uuid

from src.config.settings import get_settings
from src.repository.db import create_engine_and_session_factory
from src.repository.user_repository import UserRepository
from src.service.audit_service import build_audit_service
from src.service.auth_service import build_auth_service
from src.types.enums import Role
from src.types.errors import DomainError


class DatabaseNotEmptyError(Exception):
    pass


async def seed_admin(*, email: str, password: str, name: str) -> uuid.UUID:
    settings = get_settings()
    engine, session_factory = create_engine_and_session_factory(settings.database_url)
    try:
        async with session_factory() as session:
            user_repository = UserRepository(session)
            existing_users = sum([await user_repository.count_by_role(role) for role in Role])
            if existing_users > 0:
                raise DatabaseNotEmptyError(
                    "Refusing to seed: the database already has at least one user. "
                    "This script only bootstraps the very first account."
                )

            auth_service = build_auth_service(session)
            user = await auth_service.register(
                email=email, password=password, name=name, role=Role.ADMIN
            )
            await build_audit_service(session).log_user_created(
                user_id=user.id, correlation_id=uuid.uuid4()
            )
            await session.commit()
            return user.id
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", default=os.environ.get("ADMIN_EMAIL"))
    parser.add_argument("--name", default=os.environ.get("ADMIN_NAME"))
    args = parser.parse_args()
    password = os.environ.get("ADMIN_PASSWORD")

    if not args.email or not password or not args.name:
        parser.error(
            "--email and --name (or ADMIN_EMAIL/ADMIN_NAME) are required; ADMIN_PASSWORD must "
            "be set as an environment variable (there is no --password flag, to keep it out of "
            "shell history and process listings)"
        )

    try:
        user_id = asyncio.run(seed_admin(email=args.email, password=password, name=args.name))
    except (DatabaseNotEmptyError, DomainError) as exc:
        print(f"Bootstrap failed: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Admin account created: {args.email} (id={user_id})")


if __name__ == "__main__":
    main()
