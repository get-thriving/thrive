"""Tests for updating a person and syncing its tasks."""

from typing import Any

from jupiter.core.apps.prm.sub.person.use_case.update import (
    PersonUpdateArgs,
    PersonUpdateResult,
)
from jupiter.core.apps.prm.sub.person.use_case.update_and_sync import (
    PersonUpdateAndSyncUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    occasion_link,
    person_link,
    regen,
    tasks_of,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import (
    AccessLevel,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
)
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    inbox_task_collection_ref_id,
)
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World,
    person_ref_id: EntityId,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> PersonUpdateResult:
    fields: dict[str, UpdateAction[Any]] = {
        name: UpdateAction.do_nothing()
        for name in PersonUpdateArgs.__dataclass_fields__
        if name != "ref_id"
    }
    fields.update(
        {name: UpdateAction.change_to(value) for name, value in changes.items()}
    )
    return await world.execute(
        PersonUpdateAndSyncUseCase,
        PersonUpdateArgs(ref_id=person_ref_id, **fields),
        as_user=as_user,
    )


async def test_a_rename_renames_the_contact_and_the_catch_ups(world: World) -> None:
    """The catch up tasks carry the name."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)

    result = await _update(world, grace.ref_id, name=ContactName("Grace Murray"))

    assert str(result.updated_contact.name) == "Grace Murray"
    assert not result.updated_person.is_sync_pending
    [task] = await tasks_of(world, person_link(grace))
    assert "Grace Murray" in str(task.name)


async def test_dropping_the_catch_up_archives_its_tasks(world: World) -> None:
    """They are kept, archived."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)

    result = await _update(world, grace.ref_id, catch_up_period=None)

    assert result.updated_person.catch_up_params is None
    [task] = await tasks_of(world, person_link(grace))
    assert task.archived


async def test_a_new_period_reschedules_the_catch_ups(world: World) -> None:
    """The task becomes the month's."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)

    result = await _update(
        world, grace.ref_id, catch_up_period=RecurringTaskPeriod.MONTHLY
    )

    assert result.updated_person.catch_up_params is not None
    assert result.updated_person.catch_up_params.period == RecurringTaskPeriod.MONTHLY
    assert not result.updated_person.is_sync_pending
    [task] = await tasks_of(world, person_link(grace))
    assert task.recurring_timeline == "2026,Q2,Jun"
    assert task.due_date == ADate.from_str("2026-06-30")


async def test_a_writer_starting_catch_ups_makes_the_task_for_the_owner(
    world: World,
) -> None:
    """In the owner's workspace, where the person is."""
    bob = await another_user(world)
    grace = await a_person(world)
    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)

    await _update(
        world, grace.ref_id, as_user=bob, catch_up_period=RecurringTaskPeriod.WEEKLY
    )

    (task,) = await tasks_of(world, person_link(grace))
    assert task.inbox_task_collection.ref_id == await inbox_task_collection_ref_id(
        world
    )


async def test_a_rename_renames_the_occasions_tasks_too(world: World) -> None:
    """They carry the person's name."""
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await regen(world, grace)

    await _update(world, grace.ref_id, name=ContactName("Grace Murray"))

    tasks = await tasks_of(world, occasion_link(birthday))
    assert tasks
    assert all("Grace Murray" in str(t.name) for t in tasks)


async def test_a_writer_syncs_them_for_the_day_of_the_owner(world: World) -> None:
    """Even when it is already the next day for the writer."""
    bob = await another_user(world)
    await spend_the_evening_in_new_york(world)
    grace = await a_person(world)
    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)

    await _update(
        world, grace.ref_id, catch_up_period=RecurringTaskPeriod.DAILY, as_user=bob
    )

    [task] = await tasks_of(world, person_link(grace))
    assert task.due_date == ADate.from_str("2026-06-30")
