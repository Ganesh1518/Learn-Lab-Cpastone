"""Unit tests for AuditService's PII scrub (E5-S3 AC6, NFR-03)."""

import pytest

from src.service.audit_service import AuditService
from src.types.errors import PiiInAuditDetailsException


@pytest.mark.parametrize("pii_key", ["email", "password", "name", "token", "EMAIL"])
def test_scrub_rejects_forbidden_pii_keys(pii_key: str) -> None:
    """AC-E5-S3-6: details payloads containing email/password/name/token (any case) are
    rejected before insert."""
    with pytest.raises(PiiInAuditDetailsException) as exc_info:
        AuditService._scrub({pii_key: "some-value"})
    assert exc_info.value.code == "PII_IN_AUDIT_DETAILS"


def test_scrub_allows_non_pii_details() -> None:
    details = {"score": 70, "attempt_count": 2}
    assert AuditService._scrub(details) == details
