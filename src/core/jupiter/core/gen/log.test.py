"""Tests for the task generation log of a workspace."""

from jupiter.core.gen.log import GenLog
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_log_belongs_to_its_workspace() -> None:
    """And has nothing else."""
    log = GenLog.new_gen_log(make_domain_context(), EntityId("4"))

    assert log.workspace.ref_id == EntityId("4")


async def test_every_workspace_has_one(world: World) -> None:
    """From when it is made."""
    async with world.uow() as uow:
        log = await uow.get_for(GenLog).load_by_parent(world.workspace_ref_id)

    assert log.parent_ref_id == world.workspace_ref_id
