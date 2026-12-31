"""Builders for the history of mutations."""

from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.testing.builders import a_todo, todo_update_args
from jupiter.core.apps.todo.use_case.update import TodoTaskUpdateUseCase
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.infra.use_case.get_mutation_invocation_history import (
    GetMutationInvocationHistoryArgs,
    GetMutationInvocationHistoryResult,
    GetMutationInvocationHistoryUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def a_todo_renamed(world: World, *, as_user: EntityId | None = None) -> TodoTask:
    """A todo made, then renamed a minute later: two mutations of it."""
    todo = (await a_todo(world, "Buy milk", as_user=as_user)).new_todo_task
    # Time stands still in a test: the rename is later, so the two come in order.
    world.time.advance(minutes=1)
    await world.execute(
        TodoTaskUpdateUseCase,
        todo_update_args(todo.ref_id, name=InboxTaskName("Buy bread")),
        as_user=as_user,
    )
    return todo


async def mutations_of(
    world: World,
    *,
    as_user: EntityId | None = None,
    offset: int | None = None,
    limit: int | None = None,
) -> GetMutationInvocationHistoryResult:
    """The mutations a user ran, as their history shows them."""
    return await world.execute(
        GetMutationInvocationHistoryUseCase,
        GetMutationInvocationHistoryArgs(retrieve_offset=offset, retrieve_limit=limit),
        as_user=as_user,
    )
