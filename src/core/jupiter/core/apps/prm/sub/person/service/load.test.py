"""Tests for the service that loads a person."""

from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person.service.load import (
    PersonLoadResult,
    PersonLoadService,
)
from jupiter.core.apps.prm.testing.builders import (
    a_circle,
    a_person,
    an_occasion,
    occasion_link,
    person_link,
    regen,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _load(
    world: World,
    person: Person,
    user_ref_id: EntityId | None = None,
    *,
    include_inbox_tasks: bool = True,
    include_occasion_time_events: bool = True,
    include_publish_entity: bool = True,
    occasion_task_retrieve_offset: int = 0,
) -> PersonLoadResult:
    async with world.uow() as uow:
        return await PersonLoadService().do_it(
            uow,
            world.workspace_ref_id,
            person,
            user_ref_id=user_ref_id,
            include_inbox_tasks=include_inbox_tasks,
            include_occasion_time_events=include_occasion_time_events,
            include_publish_entity=include_publish_entity,
            occasion_task_retrieve_offset=occasion_task_retrieve_offset,
        )


async def test_a_person_is_loaded_with_all_that_hangs_off_them(world: World) -> None:
    """And off their occasions."""
    friends = await a_circle(world)
    grace = await a_person(
        world, catch_up_period=RecurringTaskPeriod.WEEKLY, circles=[friends]
    )
    birthday = await an_occasion(world, grace)
    await dress_up(world, person_link(grace), contact=False)
    await dress_up(world, occasion_link(birthday), contact=False, location=False)
    published = await publish_entity(world, person_link(grace))
    await regen(world, grace)

    result = await _load(world, grace, world.user_ref_id)

    assert result.circle_ref_ids == [friends.ref_id]
    assert result.note is not None
    assert result.location is not None
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [str(t.name) for t in result.occasion_tags_by_ref_id[birthday.ref_id]] == [
        "home"
    ]
    assert result.publish_entity is not None
    assert result.publish_entity.ref_id == published.ref_id
    assert len(result.catch_up_tasks) == result.catch_up_tasks_total_cnt == 1
    assert len(result.occasion_tasks) == result.occasion_tasks_total_cnt == 5
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None


async def test_what_is_left_out_when_asked(world: World) -> None:
    """Tasks, time blocks, publishing, and the access without a user."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    await an_occasion(world, grace)
    await publish_entity(world, person_link(grace))
    await regen(world, grace)

    result = await _load(
        world,
        grace,
        include_inbox_tasks=False,
        include_occasion_time_events=False,
        include_publish_entity=False,
    )

    assert result.catch_up_tasks == []
    assert result.catch_up_tasks_total_cnt == 0
    assert result.occasion_tasks == []
    assert result.occasion_time_event_blocks == []
    assert result.publish_entity is None
    assert result.access_status is None


async def test_the_tasks_are_paged(world: World) -> None:
    """From the offset asked for."""
    grace = await a_person(world)
    await an_occasion(world, grace)
    await regen(world, grace)

    result = await _load(world, grace, occasion_task_retrieve_offset=3)

    assert result.occasion_tasks_total_cnt == 5
    assert len(result.occasion_tasks) == 2
