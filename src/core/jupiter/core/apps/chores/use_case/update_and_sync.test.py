"""Tests for changing a chore and syncing its tasks in one call."""

from typing import Any

import pytest
from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.testing.builders import a_chore, chore_link, tasks_of
from jupiter.core.apps.chores.use_case.update import (
    ChoreUpdateArgs,
    ChoreUpdateResult,
    ChoreUpdateUseCase,
)
from jupiter.core.apps.chores.use_case.update_and_sync import (
    ChoreUpdateAndSyncUseCase,
)
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import (
    AccessLevel,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
)
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World,
    use_case: type[ChoreUpdateUseCase],
    chore: Chore,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> ChoreUpdateResult:
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in ChoreUpdateArgs.__dataclass_fields__
        if field != "ref_id"
    }
    return await world.execute(
        use_case, ChoreUpdateArgs(ref_id=chore.ref_id, **actions), as_user=as_user
    )


async def test_its_tasks_take_the_change_at_once(world: World) -> None:
    """And the chore it returns is no longer waiting to be synced."""
    chore = await a_chore(world)

    result = await _update(
        world,
        ChoreUpdateAndSyncUseCase,
        chore,
        name=ChoreName("Feed the cat"),
        eisen=Eisen.URGENT,
    )

    (task,) = await tasks_of(world, chore)
    assert str(task.name).startswith("Feed the cat")
    assert task.eisen == Eisen.URGENT
    assert result.updated_chore.name == ChoreName("Feed the cat")
    assert not result.updated_chore.is_sync_pending
    assert result.updated_chore.synced.name == ChoreName("Feed the cat")


async def test_the_plain_update_leaves_them_for_a_sync(world: World) -> None:
    """The same change, with the tasks as they were."""
    chore = await a_chore(world)

    result = await _update(
        world, ChoreUpdateUseCase, chore, name=ChoreName("Feed the cat")
    )

    (task,) = await tasks_of(world, chore)
    assert str(task.name).startswith("Water the plants")
    assert result.updated_chore.is_sync_pending


async def test_a_writer_syncs_a_shared_chore_where_it_is(world: World) -> None:
    """In the owner's workspace; a reader can do neither."""
    bob = await another_user(world, "Bob", "bob@example.com")
    carol = await another_user(world, "Carol", "carol@example.com")
    chore = await a_chore(world)
    await invite(world, chore_link(chore), bob, level=AccessLevel.WRITER)
    await invite(world, chore_link(chore), carol, level=AccessLevel.READER)

    await _update(
        world,
        ChoreUpdateAndSyncUseCase,
        chore,
        name=ChoreName("Feed the cat"),
        as_user=bob,
    )

    (task,) = await tasks_of(world, chore)
    assert str(task.name).startswith("Feed the cat")
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(
            world,
            ChoreUpdateAndSyncUseCase,
            chore,
            name=ChoreName("Mine"),
            as_user=carol,
        )


async def test_a_writer_syncs_it_for_the_day_of_its_owner(world: World) -> None:
    """No task is made for the writer's, though it is already the next one."""
    bob = await another_user(world)
    await spend_the_evening_in_new_york(world)
    chore = await a_chore(world, period=RecurringTaskPeriod.DAILY)
    await invite(world, chore_link(chore), bob, level=AccessLevel.WRITER)

    await _update(
        world,
        ChoreUpdateAndSyncUseCase,
        chore,
        name=ChoreName("Feed the cat"),
        as_user=bob,
    )

    assert [task.due_date for task in await tasks_of(world, chore)] == [
        ADate.from_str("2026-06-30")
    ]
