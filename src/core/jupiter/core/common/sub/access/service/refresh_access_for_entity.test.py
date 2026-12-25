"""Tests for the base of the services that refresh access after grants change."""

import pytest
from jupiter.core.common.sub.access.service.refresh_access_for_entity import (
    RefreshAccessForEntityService,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainUnitOfWork


class _Recording(RefreshAccessForEntityService):
    def __init__(self) -> None:
        self.refreshed: list[EntityId] = []

    async def refresh_for_entity(
        self, ctx: DomainContext, uow: DomainUnitOfWork, entity_ref_id: EntityId
    ) -> None:
        self.refreshed.append(entity_ref_id)


def test_it_is_abstract() -> None:
    """Each hierarchy says how its access is refreshed."""
    with pytest.raises(TypeError):
        RefreshAccessForEntityService()  # type: ignore[abstract]


async def test_a_subclass_refreshes_an_entity(world: World) -> None:
    """Given a unit of work and the entity's id."""
    service = _Recording()
    async with world.uow() as uow:
        await service.refresh_for_entity(make_domain_context(), uow, EntityId("7"))

    assert service.refreshed == [EntityId("7")]
