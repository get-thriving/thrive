"""Tests for the group of push integrations of a workspace."""

from jupiter.core.push_integrations.group import PushIntegrationGroup
from jupiter.core.push_integrations.sub.email.task_collection import EmailTaskCollection
from jupiter.core.push_integrations.sub.slack.task_collection import SlackTaskCollection
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_group_belongs_to_its_workspace() -> None:
    """And nothing else."""
    group = PushIntegrationGroup.new_push_integration_group(
        make_domain_context(), workspace_ref_id=EntityId("7")
    )

    assert group.workspace.ref_id == EntityId("7")


async def test_a_workspace_has_a_group_with_both_collections(world: World) -> None:
    """Made when the workspace was."""
    async with world.uow() as uow:
        group = await uow.get_for(PushIntegrationGroup).load_by_parent(
            world.workspace_ref_id
        )
        email = await uow.get_for(EmailTaskCollection).load_by_parent(group.ref_id)
        slack = await uow.get_for(SlackTaskCollection).load_by_parent(group.ref_id)

    assert email.push_integration_group.ref_id == group.ref_id
    assert slack.push_integration_group.ref_id == group.ref_id
