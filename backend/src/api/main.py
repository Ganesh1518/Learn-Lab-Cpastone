"""FastAPI app factory: CORS, middleware, and router registration.

Depends on service/, types/ only. Engine/session-factory construction and lifespan wiring are
the composition root's job (src/main.py) — this keeps api/ from importing repository/ directly
(specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere").
"""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.api.middleware.correlation_id import CorrelationIdMiddleware
from src.api.middleware.logging import RequestLoggingMiddleware, configure_json_logging
from src.api.routers import (
    admin_router,
    auth_router,
    courses_router,
    enrollments_router,
    health_router,
    learners_router,
    lessons_router,
    modules_router,
    quizzes_router,
)
from src.types.errors import DomainError

Lifespan = Callable[[FastAPI], AbstractAsyncContextManager[None]]


async def domain_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)  # guaranteed by add_exception_handler registration below
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message, "details": {}}},
    )


def create_app(
    *,
    session_factory: async_sessionmaker[AsyncSession],
    allowed_origins: list[str],
    lifespan: Lifespan | None = None,
) -> FastAPI:
    configure_json_logging()

    app = FastAPI(title="LearnLab API", version="0.1.0", lifespan=lifespan)
    app.state.session_factory = session_factory

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(CorrelationIdMiddleware)

    app.add_exception_handler(DomainError, domain_error_handler)

    app.include_router(auth_router.router, prefix="/api/auth", tags=["auth"])
    app.include_router(admin_router.router, prefix="/api/admin", tags=["admin"])
    app.include_router(learners_router.router, prefix="/api/learners", tags=["learners"])
    app.include_router(courses_router.router, prefix="/api/courses", tags=["courses"])
    app.include_router(modules_router.router, prefix="/api/courses", tags=["modules"])
    app.include_router(lessons_router.router, prefix="/api/courses", tags=["lessons"])
    app.include_router(quizzes_router.router, prefix="/api", tags=["quizzes"])
    app.include_router(enrollments_router.router, prefix="/api", tags=["enrollments"])
    app.include_router(health_router.router, prefix="", tags=["health"])

    return app
