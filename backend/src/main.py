"""uvicorn entrypoint & composition root — `uv run uvicorn src.main:app`.

Wires config, the repository engine, and the FastAPI app together. This is the one place
allowed to import across every layer; src/api/main.py itself stays free of repository/config
imports so the layering rule ("no api/ -> repository/ imports") holds inside api/.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.api.main import create_app
from src.config.settings import get_settings
from src.repository.db import create_engine_and_session_factory

_settings = get_settings()
_engine, _session_factory = create_engine_and_session_factory(_settings.database_url)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    yield
    await _engine.dispose()


app = create_app(
    session_factory=_session_factory,
    allowed_origins=_settings.allowed_origins_list,
    lifespan=_lifespan,
)

__all__ = ["app"]
