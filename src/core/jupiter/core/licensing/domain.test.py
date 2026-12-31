"""Tests for a user's license domain."""

from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


def test_a_new_domain_belongs_to_its_user() -> None:
    """It hangs off the user it is made for, from the time it is made."""
    domain = LicenseDomain.new_license_domain(make_domain_context(), EntityId("7"))

    assert domain.user.ref_id == EntityId("7")
    assert domain.created_time == DEFAULT_TEST_TIME
    assert not domain.archived
