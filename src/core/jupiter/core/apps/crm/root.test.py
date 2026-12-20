"""Tests for the CRM domain."""

import pytest
from jupiter.core.apps.crm.root import (
    THE_CRM_DOMAIN_REF_ID,
    CRMDomain,
    CRMDomainNotFoundError,
    CRMDomainRepository,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


def test_the_domain_is_never_made_in_code() -> None:
    """The migrations made the one there is."""
    with pytest.raises(RuntimeError, match="never be created directly"):
        CRMDomain.new_crm_domain(make_domain_context())


def test_a_missing_domain_is_a_missing_entity() -> None:
    """Callers can treat it like any other."""
    assert issubclass(CRMDomainNotFoundError, EntityNotFoundError)


async def test_there_is_one_domain(world: World) -> None:
    """With the known id."""
    async with world.uow() as uow:
        domain = await uow.get(CRMDomainRepository).load_the_crm_domain()

    assert domain.ref_id == THE_CRM_DOMAIN_REF_ID
