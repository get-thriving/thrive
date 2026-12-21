"""Tests for removing a Slack task."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.sub.slack.use_case.remove import (
    SlackTaskRemoveArgs,
    SlackTaskRemoveUseCase,
)
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    inbox_tasks_of,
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


async def _remove(
    world: World, task: SlackTask, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        SlackTaskRemoveUseCase, SlackTaskRemoveArgs(ref_id=task.ref_id), as_user=as_user
    )


async def test_the_task_and_its_inbox_task_are_gone(world: World) -> None:
    """Even an archived inbox task."""
    await with_push_integrations(world)
    task = await a_slack_task(world)

    await _remove(world, task)

    assert await _stored(world, task) is None
    assert await inbox_tasks_of(world, task) == []


async def test_only_the_owner_removes_it(world: World) -> None:
    """Another user is refused."""
    await with_push_integrations(world)
    task = await a_slack_task(world)
    bob = await _bob(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _remove(world, task, as_user=bob)

    assert await _stored(world, task) is not None


async def test_slack_tasks_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await with_push_integrations(world)
    task = await a_slack_task(world)
    await with_push_integrations(world, on=False)

    with pytest.raises(UnavailableForContextError):
        await _remove(world, task)
