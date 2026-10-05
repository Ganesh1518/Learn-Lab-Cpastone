"""NFR-06: structured JSON logs with request correlation IDs."""

import json
import logging
import uuid

from httpx import AsyncClient

from src.api.middleware.correlation_id import CORRELATION_ID_HEADER
from src.api.middleware.logging import JsonFormatter


async def test_response_includes_correlation_id_header(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert CORRELATION_ID_HEADER in response.headers
    assert len(response.headers[CORRELATION_ID_HEADER]) > 0


async def test_correlation_id_is_propagated_when_supplied_on_request(client: AsyncClient) -> None:
    supplied_id = "11111111-1111-1111-1111-111111111111"

    response = await client.get("/health", headers={CORRELATION_ID_HEADER: supplied_id})

    assert response.headers[CORRELATION_ID_HEADER] == supplied_id


async def test_malformed_correlation_id_header_falls_back_to_a_fresh_uuid(
    client: AsyncClient,
) -> None:
    """A malformed x-correlation-id header must never crash the request — the middleware
    rejects it and generates a fresh UUID instead of echoing invalid client input back for a
    downstream uuid.UUID() parse (e.g. audit logging) to crash on."""
    response = await client.get("/health", headers={CORRELATION_ID_HEADER: "not-a-uuid"})

    assert response.status_code == 200
    returned_id = response.headers[CORRELATION_ID_HEADER]
    assert returned_id != "not-a-uuid"
    uuid.UUID(returned_id)


async def test_malformed_correlation_id_header_on_register_does_not_crash(
    client: AsyncClient,
) -> None:
    """Reproduces the reported crash: a malformed header reaching
    POST /api/auth/register (which converts the correlation id to a UUID for the audit log)
    must return 201, not a raw 500."""
    response = await client.post(
        "/api/auth/register",
        json={
            "email": "correlation.bug@example.com",
            "password": "correct-horse-battery",
            "name": "Correlation Bug",
        },
        headers={CORRELATION_ID_HEADER: "abc"},
    )

    assert response.status_code == 201
    uuid.UUID(response.headers[CORRELATION_ID_HEADER])


async def test_request_log_lines_are_valid_json_with_correlation_id(
    client: AsyncClient, caplog
) -> None:
    with caplog.at_level(logging.INFO, logger="learnlab.request"):
        await client.get("/health")

    request_log_records = [r for r in caplog.records if r.name == "learnlab.request"]
    assert len(request_log_records) == 1

    formatted = JsonFormatter().format(request_log_records[0])
    payload = json.loads(formatted)

    assert payload["message"] == "request_completed"
    assert payload["method"] == "GET"
    assert payload["path"] == "/health"
    assert payload["status_code"] == 200
    assert "correlation_id" in payload
    assert "duration_ms" in payload
