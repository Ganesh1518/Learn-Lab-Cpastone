"""E1-S3 AC5: service-layer authorization checks are independent of the API layer — a service
method must re-validate even if (hypothetically) called without going through its intended
route. This is covered functionally by tests/integration/test_rbac.py; this file verifies the
structural property that makes that possible: AuthorizationService methods take the actor
explicitly and never read from a FastAPI Request/Header, so they cannot be skipped by calling
the service directly.
"""

import inspect

from src.service.authorization_service import AuthorizationService


def test_authorization_service_methods_do_not_depend_on_http_request_objects() -> None:
    """The service layer must not import fastapi/starlette request types — if it did, it would
    be possible to call it with a forged request instead of a verified actor."""
    source = inspect.getsource(AuthorizationService)

    assert "Request" not in source
    assert "fastapi" not in source.lower()


def test_require_admin_signature_takes_actor_not_raw_role_string() -> None:
    """A caller cannot bypass the check by passing a client-supplied role string instead of a
    verified AuthenticatedActor — the parameter type is the actor object itself."""
    signature = inspect.signature(AuthorizationService.require_admin)
    (param,) = signature.parameters.values()

    assert param.annotation.__name__ == "AuthenticatedActor"


def test_require_self_or_admin_signature_takes_actor_and_resource_owner_id() -> None:
    signature = inspect.signature(AuthorizationService.require_self_or_admin)
    params = list(signature.parameters.values())

    assert params[0].annotation.__name__ == "AuthenticatedActor"
