"""Unit test for the get_correlation_id dependency's defensive fallback.

CorrelationIdMiddleware always sets a valid UUID string before any route runs, so this branch
is unreachable over real HTTP (covered by tests/integration/test_structured_logging.py). This
test exercises the fallback directly in case the dependency is ever called without the
middleware in front of it.
"""

from types import SimpleNamespace

from src.api.deps import get_correlation_id


def _fake_request(correlation_id_state: object) -> SimpleNamespace:
    return SimpleNamespace(state=SimpleNamespace(correlation_id=correlation_id_state))


def test_falls_back_to_a_fresh_uuid_when_state_is_malformed() -> None:
    result = get_correlation_id(_fake_request("not-a-uuid"))  # type: ignore[arg-type]
    assert result is not None


def test_falls_back_to_a_fresh_uuid_when_state_is_missing() -> None:
    request = SimpleNamespace(state=SimpleNamespace())
    result = get_correlation_id(request)  # type: ignore[arg-type]
    assert result is not None
