"""Tests for the one access domain, which holds every grant, request and status."""

import pytest
from jupiter.core.common.sub.access.root import (
    THE_ACCESS_DOMAIN_REF_ID,
    AccessDomain,
    AccessDomainNotFoundError,
    AccessDomainRepository,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


def test_it_is_never_made_by_hand() -> None:
    """The migrations make the one there is."""
    with pytest.raises(RuntimeError, match="singleton"):
        AccessDomain.new_access_domain(make_domain_context())


def test_not_finding_it_is_not_finding_an_entity() -> None:
    """So it is handled like any missing entity."""
    assert issubclass(AccessDomainNotFoundError, EntityNotFoundError)


async def test_there_is_one_from_the_start(world: World) -> None:
    """With the well known id."""
    async with world.uow() as uow:
        domain = await uow.get(AccessDomainRepository).load_the_access_domain()

    assert domain.ref_id == THE_ACCESS_DOMAIN_REF_ID
