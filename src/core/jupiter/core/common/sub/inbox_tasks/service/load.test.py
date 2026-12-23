"""Tests for loading an inbox task with the entities around it."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import AccessStatusRepository
from jupiter.core.common.sub.inbox_tasks.service.load import InboxTaskLoadService
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_big_plan_task,
    a_chore_task,
    a_todo_task,
)
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    an_email_task,
    inbox_tasks_of,
    with_push_integrations,
)
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_todo_task_comes_with_its_todo(world: World) -> None:
    """And with the user who owns it."""
    task = await a_todo_task(world)

    async with world.uow() as uow:
        result = await InboxTaskLoadService().do_it(
            uow, task, user_ref_id=world.user_ref_id
        )

    assert result.inbox_task.ref_id == task.ref_id
    assert result.todo_task is not None
    assert result.todo_task.ref_id == task.owner.ref_id
    assert result.chore is None
    assert result.big_plan is None
    assert result.owner.ref_id == world.user_ref_id


async def test_a_task_whose_owner_has_no_owner_user_is_not_loaded(
    world: World,
) -> None:
    """Without anyone to stand in for the owner either."""
    task = await a_todo_task(world)
    async with world.uow() as uow:
        repository = uow.get(AccessStatusRepository)
        for status in await repository.find_all_for_entity(task.owner):
            await repository.remove(status.raw_key)

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError, match="owner user of inbox task"):
            await InboxTaskLoadService().do_it(uow, task)


async def test_a_generated_task_comes_with_its_source(world: World) -> None:
    """A chore's with its chore, a big plan's with its plan."""
    chore_task = await a_chore_task(world)
    big_plan = await a_big_plan(world)
    big_plan_task = await a_big_plan_task(world, big_plan)

    async with world.uow() as uow:
        for_chore = await InboxTaskLoadService().do_it(uow, chore_task)
        for_big_plan = await InboxTaskLoadService().do_it(
            uow, big_plan_task, user_ref_id=world.user_ref_id
        )

    assert for_chore.chore is not None
    assert for_chore.chore.ref_id == chore_task.owner.ref_id
    assert for_chore.chore_stack is None
    assert for_chore.todo_task is None
    assert for_chore.access_status is None
    assert for_big_plan.big_plan is not None
    assert for_big_plan.big_plan.ref_id == big_plan.ref_id


async def test_the_task_of_an_email_or_slack_task_comes_with_it(
    world: World,
) -> None:
    """And with nothing else it could be for."""
    await with_push_integrations(world)
    email = await an_email_task(world)
    slack = await a_slack_task(world)
    [email_task] = await inbox_tasks_of(world, email)
    [slack_task] = await inbox_tasks_of(world, slack)

    async with world.uow() as uow:
        for_email = await InboxTaskLoadService().do_it(uow, email_task)
        for_slack = await InboxTaskLoadService().do_it(uow, slack_task)

    assert for_email.email_task is not None
    assert for_email.email_task.ref_id == email.ref_id
    assert for_email.slack_task is None
    assert for_email.todo_task is None
    assert for_slack.slack_task is not None
    assert for_slack.slack_task.ref_id == slack.ref_id
    assert for_slack.email_task is None
