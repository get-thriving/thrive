"""Tests for the todo tasks of a workspace."""

from jupiter.core.apps.todo.domain import TodoDomain
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_domain_belongs_to_its_workspace() -> None:
    """It holds the todo tasks of one workspace."""
    domain = TodoDomain.new_todo_domain(make_domain_context(), EntityId("3"))

    assert domain.workspace.ref_id == EntityId("3")


async def test_each_workspace_has_one_holding_its_todo_tasks(world: World) -> None:
    """It is made with the workspace, and the todo tasks made go in it."""
    created = await a_todo(world)

    async with world.uow() as uow:
        domain = await uow.get_for(TodoDomain).load_by_parent(world.workspace_ref_id)
        tasks = await uow.get_for(TodoTask).find_all(domain.ref_id)

    assert domain.workspace.ref_id == world.workspace_ref_id
    assert [task.ref_id for task in tasks] == [created.new_todo_task.ref_id]
