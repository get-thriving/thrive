"""Tests for finding the Slack tasks of a workspace."""

import pytest
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.sub.slack.use_case.archive import (
    SlackTaskArchiveArgs,
    SlackTaskArchiveUseCase,
)
from jupiter.core.push_integrations.sub.slack.use_case.find import (
    SlackTaskFindArgs,
    SlackTaskFindResult,
    SlackTaskFindUseCase,
)
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    with_push_integrations,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def _stored(world: World, task: SlackTask) -> SlackTask | None:
    async with world.uow() as uow:
        try:
            return await uow.get_for(SlackTask).load_by_id(
                task.ref_id, allow_archived=True
            )
        except EntityNotFoundError:
            return None


async def _bob(world: World) -> EntityId:
    bob = await another_user(world, "Bob")
    await with_push_integrations(world, await workspace_of(world, bob))
    return bob


async def _find(
    world: World,
    *,
    allow_archived: bool | None = None,
    with_inbox_tasks: bool | None = None,
    filter_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> SlackTaskFindResult:
    return await world.execute(
        SlackTaskFindUseCase,
        SlackTaskFindArgs(
            allow_archived=allow_archived,
            include_inbox_tasks=with_inbox_tasks,
            filter_ref_ids=filter_ref_ids,
        ),
        as_user=as_user,
    )


async def test_the_tasks_are_found(world: World) -> None:
    """Archived ones only when asked; only those asked for; inbox tasks when asked."""
    await with_push_integrations(world)
    first = await a_slack_task(world)
    second = await a_slack_task(world, "Can you review the budget?")
    gone = await a_slack_task(world, "Old news")
    await world.execute(
        SlackTaskArchiveUseCase, SlackTaskArchiveArgs(ref_id=gone.ref_id)
    )

    live = await _find(world)
    everything = await _find(world, allow_archived=True, with_inbox_tasks=True)
    some = await _find(world, filter_ref_ids=[second.ref_id, gone.ref_id])

    assert {e.slack_task.ref_id for e in live.entries} == {first.ref_id, second.ref_id}
    assert all(e.inbox_task is None for e in live.entries)
    assert len(everything.entries) == 3
    assert all(
        e.inbox_task is not None and e.inbox_task.owner.ref_id == e.slack_task.ref_id
        for e in everything.entries
    )
    assert [e.slack_task.ref_id for e in some.entries] == [second.ref_id]


async def test_another_user_finds_only_their_own(world: World) -> None:
    """Even when they name the tasks of others."""
    await with_push_integrations(world)
    mine = await a_slack_task(world)
    bob = await _bob(world)
    bobs = await a_slack_task(world, "Can you review the budget?", as_user=bob)

    result = await _find(world, as_user=bob)
    named = await _find(world, filter_ref_ids=[mine.ref_id], as_user=bob)

    assert [e.slack_task.ref_id for e in result.entries] == [bobs.ref_id]
    assert named.entries == []


async def test_slack_tasks_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    with pytest.raises(UnavailableForContextError):
        await _find(world)
