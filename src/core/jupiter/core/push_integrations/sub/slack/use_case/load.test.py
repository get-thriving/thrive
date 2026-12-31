"""Tests for loading a Slack task."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.sub.slack.use_case.archive import (
    SlackTaskArchiveArgs,
    SlackTaskArchiveUseCase,
)
from jupiter.core.push_integrations.sub.slack.use_case.load import (
    SlackTaskLoadArgs,
    SlackTaskLoadResult,
    SlackTaskLoadUseCase,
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


async def _load(
    world: World,
    task: SlackTask,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> SlackTaskLoadResult:
    return await world.execute(
        SlackTaskLoadUseCase,
        SlackTaskLoadArgs(ref_id=task.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_a_task_comes_with_its_inbox_task(world: World) -> None:
    """None before it is generated."""
    await with_push_integrations(world)
    generated = await a_slack_task(world)
    waiting = await a_slack_task(world, "Can you review the budget?", generated=False)

    with_inbox_task = await _load(world, generated)
    without = await _load(world, waiting)

    assert with_inbox_task.slack_task.ref_id == generated.ref_id
    assert with_inbox_task.inbox_task is not None
    assert with_inbox_task.inbox_task.owner.ref_id == generated.ref_id
    assert without.inbox_task is None


async def test_an_archived_task_only_when_asked(world: World) -> None:
    """With its archived inbox task."""
    await with_push_integrations(world)
    task = await a_slack_task(world)
    await world.execute(
        SlackTaskArchiveUseCase, SlackTaskArchiveArgs(ref_id=task.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await _load(world, task)
    result = await _load(world, task, allow_archived=True)
    assert result.slack_task.archived
    assert result.inbox_task is not None
    assert result.inbox_task.archived


async def test_another_user_cannot_load_it(world: World) -> None:
    """It is not theirs."""
    await with_push_integrations(world)
    task = await a_slack_task(world)
    bob = await _bob(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, task, as_user=bob)


async def test_slack_tasks_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await with_push_integrations(world)
    task = await a_slack_task(world)
    await with_push_integrations(world, on=False)

    with pytest.raises(UnavailableForContextError):
        await _load(world, task)
