"""Tests for the search domain of a workspace."""

from jupiter.core.common.sub.search.domain import SearchDomain
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import ParentLink


def test_a_new_search_domain_belongs_to_a_workspace() -> None:
    domain = SearchDomain.new_search_domain(make_domain_context(), EntityId("7"))

    assert domain.workspace == ParentLink(EntityId("7"))


async def test_every_workspace_has_one(world: World) -> None:
    """Made when the workspace is."""
    async with world.uow() as uow:
        domain = await uow.get_for(SearchDomain).load_by_parent(world.workspace_ref_id)

    assert domain.workspace.ref_id == world.workspace_ref_id
