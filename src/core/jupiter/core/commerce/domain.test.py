"""Tests for the commerce domain, the one place what was sold sits."""

import pytest
from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID, CommerceDomain
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId


def test_there_is_one_and_it_is_not_made_in_code() -> None:
    """The migrations make it, at ref id 1; building another is a bug."""
    assert EntityId("1") == THE_COMMERCE_DOMAIN_REF_ID
    with pytest.raises(RuntimeError, match="singleton"):
        CommerceDomain.new_commerce_domain(make_domain_context())
