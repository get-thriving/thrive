"""Tests for generating the tasks of a chore again."""

import pytest
from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    chore_link,
    tasks_of,
)
from jupiter.core.apps.chores.use_case.regen import ChoreRegenArgs, ChoreRegenUseCase
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    inbox_task_collection_ref_id,
)
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.update_action import UpdateAction


async def _lose_its_tasks(world: World, chore: Chore) -> None:
    for task in await tasks_of(world, chore):
        async with world.uow() as uow:
            await InboxTaskRemoveService().do_it(
                world.domain_context(), uow, NoOpProgressReporter(), task
            )


async def test_the_task_for_this_week_is_made_again(world: World) -> None:
    """When it went missing."""
    chore = await a_chore(world)
    await _lose_its_tasks(world, chore)

    await world.execute(ChoreRegenUseCase, ChoreRegenArgs(ref_id=chore.ref_id))

    assert len(await tasks_of(world, chore)) == 1


async def test_the_tasks_follow_the_chore_again(world: World) -> None:
    """Even when nothing seems to have changed."""
    chore = await a_chore(world)
    async with world.uow() as uow:
        stored = await uow.get_for(Chore).load_by_id(chore.ref_id)
        await uow.get_for(Chore).save(
            stored.update(
                world.domain_context(),
                name=UpdateAction.change_to(ChoreName("Feed the cat")),
                aspect_ref_id=UpdateAction.do_nothing(),
                chapter_ref_id=UpdateAction.do_nothing(),
                goal_ref_id=UpdateAction.do_nothing(),
                stack_ref_id=UpdateAction.do_nothing(),
                is_key=UpdateAction.do_nothing(),
                gen_params=UpdateAction.do_nothing(),
                scheduling_params=UpdateAction.do_nothing(),
                must_do=UpdateAction.do_nothing(),
                start_at_date=UpdateAction.do_nothing(),
                end_at_date=UpdateAction.do_nothing(),
                suspended=UpdateAction.do_nothing(),
            )
        )

    await world.execute(ChoreRegenUseCase, ChoreRegenArgs(ref_id=chore.ref_id))

    (task,) = await tasks_of(world, chore)
    assert str(task.name).startswith("Feed the cat")


async def test_a_writer_regenerates_a_shared_chore(world: World) -> None:
    """In the owner's workspace, where the chore and its tasks are."""
    bob = await another_user(world)
    chore = await a_chore(world)
    await invite(world, chore_link(chore), bob, level=AccessLevel.WRITER)
    await _lose_its_tasks(world, chore)

    await world.execute(
        ChoreRegenUseCase, ChoreRegenArgs(ref_id=chore.ref_id), as_user=bob
    )

    (task,) = await tasks_of(world, chore)
    assert task.inbox_task_collection.ref_id == await inbox_task_collection_ref_id(
        world
    )


async def test_a_reader_cannot_regenerate_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    chore = await a_chore(world)
    await invite(world, chore_link(chore), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ChoreRegenUseCase, ChoreRegenArgs(ref_id=chore.ref_id), as_user=bob
        )


async def test_a_writer_regenerates_it_for_the_day_of_its_owner(world: World) -> None:
    """Even when it is already the next day for the writer."""
    bob = await another_user(world)
    await spend_the_evening_in_new_york(world)
    chore = await a_chore(world, period=RecurringTaskPeriod.DAILY)
    await invite(world, chore_link(chore), bob, level=AccessLevel.WRITER)
    await _lose_its_tasks(world, chore)

    await world.execute(
        ChoreRegenUseCase, ChoreRegenArgs(ref_id=chore.ref_id), as_user=bob
    )

    assert [task.due_date for task in await tasks_of(world, chore)] == [
        ADate.from_str("2026-06-30")
    ]
