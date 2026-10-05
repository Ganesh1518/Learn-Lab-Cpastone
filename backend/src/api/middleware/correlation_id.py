"""Generates/propagates the x-correlation-id header for every request/response (NFR-06).

A client-supplied header that is not a valid UUID is rejected rather than echoed back: letting
arbitrary client input flow downstream (e.g. into audit logging's uuid.UUID() parse in
src/api/routers/auth_router.py) turns a malformed header into an unhandled 500.
"""

import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

CORRELATION_ID_HEADER = "x-correlation-id"


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        correlation_id = _parse_or_generate(request.headers.get(CORRELATION_ID_HEADER))
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers[CORRELATION_ID_HEADER] = correlation_id
        return response


def _parse_or_generate(raw_value: str | None) -> str:
    if raw_value is not None:
        try:
            return str(uuid.UUID(raw_value))
        except ValueError:
            pass
    return str(uuid.uuid4())
