"""Tests for regenerating the tasks of a person."""

import pytest
from jupiter.core.apps.prm.sub.person.use_case.regen import (
    PersonRegenArgs,
    PersonRegenUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    blocks_of,
    occasion_link,
    person_link,
    regen,
    tasks_of,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    inbox_task_collection_ref_id,
)
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate


async def test_regen_makes_the_catch_up_and_five_years_of_occasions(
    world: World,
) -> None:
    """A task and a time block for each of the next five birthdays."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    birthday = await an_occasion(world, grace)

    await regen(world, grace)
    await regen(world, grace)

    assert len(await tasks_of(world, person_link(grace))) == 1
    tasks = await tasks_of(world, occasion_link(birthday))
    blocks = await blocks_of(world, birthday)
    assert sorted(t.due_date for t in tasks if t.due_date) == [
        ADate.from_str(f"{year}-12-09") for year in range(2026, 2031)
    ]
    assert sorted(b.start_date for b in blocks) == [
        ADate.from_str(f"{year}-12-09") for year in range(2026, 2031)
    ]


async def test_only_who_can_write_the_person_regenerates_them(world: World) -> None:
    """A stranger cannot."""
    bob = await another_user(world)
    grace = await a_person(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            PersonRegenUseCase, PersonRegenArgs(ref_id=grace.ref_id), as_user=bob
        )


async def test_a_writer_regenerates_a_shared_person(world: World) -> None:
    """In the owner's workspace, where the person and their tasks are."""
    bob = await another_user(world)
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)

    await world.execute(
        PersonRegenUseCase, PersonRegenArgs(ref_id=grace.ref_id), as_user=bob
    )

    tasks = await tasks_of(world, occasion_link(birthday))
    assert len(tasks) == 5
    owners = await inbox_task_collection_ref_id(world)
    assert all(task.inbox_task_collection.ref_id == owners for task in tasks)


async def test_a_writer_regenerates_them_for_the_day_of_the_owner(
    world: World,
) -> None:
    """Even when it is already the next day for the writer."""
    bob = await another_user(world)
    await spend_the_evening_in_new_york(world)
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.DAILY)
    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)

    await world.execute(
        PersonRegenUseCase, PersonRegenArgs(ref_id=grace.ref_id), as_user=bob
    )

    [task] = await tasks_of(world, person_link(grace))
    assert task.due_date == ADate.from_str("2026-06-30")
