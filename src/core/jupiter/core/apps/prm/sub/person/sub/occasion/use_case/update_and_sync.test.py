"""Tests for updating an occasion and syncing its tasks and blocks."""

from typing import Any

from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.apps.prm.sub.person.sub.occasion.name import OccasionName
from jupiter.core.apps.prm.sub.person.sub.occasion.use_case.update import (
    OccasionUpdateArgs,
    OccasionUpdateResult,
)
from jupiter.core.apps.prm.sub.person.sub.occasion.use_case.update_and_sync import (
    OccasionUpdateAndSyncUseCase,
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
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World, ref_id: EntityId, **changes: Any
) -> OccasionUpdateResult:
    fields: dict[str, UpdateAction[Any]] = {
        name: UpdateAction.do_nothing()
        for name in OccasionUpdateArgs.__dataclass_fields__
        if name != "ref_id"
    }
    fields.update(
        {name: UpdateAction.change_to(value) for name, value in changes.items()}
    )
    return await world.execute(
        OccasionUpdateAndSyncUseCase, OccasionUpdateArgs(ref_id=ref_id, **fields)
    )


async def test_a_new_date_moves_its_tasks_and_blocks(world: World) -> None:
    """Each to the new day in its own year."""
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await regen(world, grace)

    result = await _update(
        world,
        birthday.ref_id,
        name=OccasionName("Name day"),
        kind=OccasionKind.HOLIDAY,
        date=Birthday.build(1, 11),
    )

    assert result.updated_occasion.kind == OccasionKind.HOLIDAY
    assert not result.updated_occasion.is_sync_pending
    tasks = await tasks_of(world, occasion_link(birthday))
    assert sorted(t.due_date for t in tasks if t.due_date) == [
        ADate.from_str(f"{year}-11-01") for year in range(2026, 2031)
    ]
    blocks = await blocks_of(world, birthday)
    assert sorted(b.start_date for b in blocks) == [
        ADate.from_str(f"{year}-11-01") for year in range(2026, 2031)
    ]


async def test_its_person_is_synced_for_the_day_of_the_user(world: World) -> None:
    """No catch up is made for the next day, which it already is in UTC."""
    await spend_the_evening_in_new_york(world)
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.DAILY)
    birthday = await an_occasion(world, grace)

    await _update(world, birthday.ref_id, name=OccasionName("Name day"))

    [task] = await tasks_of(world, person_link(grace))
    assert task.due_date == ADate.from_str("2026-06-30")
