"""Tests for loading a habit with what hangs off it."""

from typing import Any

from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.service.load import HabitLoadService
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    an_inactive_period,
    tasks_of,
)
from jupiter.core.apps.habits.testing.dressed_up import a_dressed_up_habit
from jupiter.core.apps.life_plan.testing.builders import the_root_aspect
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.testing.builders import store_habit_task
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


async def _load(world: World, habit: Habit, **options: Any) -> Any:
    async with world.uow() as uow:
        return await HabitLoadService(world.time).do_it(
            uow, world.workspace_ref_id, habit, **options
        )


async def _archive_task(world: World, task: InboxTask) -> None:
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            task.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )


async def test_a_bare_habit_is_loaded(world: World) -> None:
    """In the root aspect, with its task for the week and no access status."""
    habit = await a_habit(world)

    result = await _load(world, habit)

    assert result.habit == habit
    assert result.aspect == await the_root_aspect(world)
    assert (result.stack, result.chapter, result.goal) == (None, None, None)
    assert (result.location, result.note, result.publish_entity) == (None, None, None)
    assert (result.tags, result.contacts, result.time_event_blocks) == ([], [], [])
    assert len(result.inbox_tasks) == 1
    assert result.inbox_tasks_total_cnt == 1
    assert result.inbox_tasks_page_size == InboxTaskRepository.PAGE_SIZE
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None


async def test_a_habit_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """Its stack, time blocks, links, note, publishing, and the asker's access."""
    habit = await a_dressed_up_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)

    result = await _load(world, habit, user_ref_id=world.user_ref_id)

    assert result.stack is not None
    assert result.stack.ref_id == stack.ref_id
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.location is not None
    assert result.note is not None
    assert len(result.time_event_blocks) == 1
    assert result.publish_entity is not None
    assert result.access_status is not None
    assert result.access_status.user_ref_id == world.user_ref_id


async def test_its_publishing_can_be_left_out(world: World) -> None:
    """As a public page does, which has no use for it."""
    habit = await a_dressed_up_habit(world)

    result = await _load(world, habit, include_publish_entity=False)

    assert result.publish_entity is None


async def test_the_task_count_takes_in_the_archived_tasks_the_pages_show(
    world: World,
) -> None:
    """The pages hold archived tasks, so the count must too, or they run out early."""
    habit = await a_habit(world)
    (this_week,) = await tasks_of(world, habit)
    await _archive_task(world, this_week)

    result = await _load(world, habit)

    assert [it.ref_id for it in result.inbox_tasks] == [this_week.ref_id]
    assert result.inbox_tasks_total_cnt == 1


async def test_the_pages_start_where_asked(world: World) -> None:
    """Newest first, a page at a time."""
    habit = await a_habit(world)
    for minutes in range(1, InboxTaskRepository.PAGE_SIZE + 2):
        await store_habit_task(
            world, habit.ref_id, at=DEFAULT_TEST_TIME.add_minutes(minutes)
        )

    first = await _load(world, habit)
    second = await _load(
        world, habit, inbox_task_retrieve_offset=InboxTaskRepository.PAGE_SIZE
    )

    assert len(first.inbox_tasks) == InboxTaskRepository.PAGE_SIZE
    assert len(second.inbox_tasks) == 2
    assert first.inbox_tasks_total_cnt == InboxTaskRepository.PAGE_SIZE + 2


async def test_active_tasks_are_all_given_without_pages(world: World) -> None:
    """For the time plan's activity panel: what is still to do, archived left out."""
    habit = await a_habit(world)
    for minutes in range(1, InboxTaskRepository.PAGE_SIZE + 2):
        await store_habit_task(
            world, habit.ref_id, at=DEFAULT_TEST_TIME.add_minutes(minutes)
        )
    await store_habit_task(
        world,
        habit.ref_id,
        at=DEFAULT_TEST_TIME.add_minutes(100),
        completed_at=DEFAULT_TEST_TIME.add_minutes(101),
    )
    (*_, this_week) = await tasks_of(world, habit)
    await _archive_task(world, this_week)

    result = await _load(world, habit, only_active_inbox_tasks=True)

    assert len(result.inbox_tasks) == InboxTaskRepository.PAGE_SIZE + 1
    assert result.inbox_tasks_total_cnt == InboxTaskRepository.PAGE_SIZE + 1


async def test_an_archived_habit_comes_with_its_archived_stack(world: World) -> None:
    """When archived ones are asked for."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)
    async with world.uow() as uow:
        await uow.get_for(Habit).save(
            (await uow.get_for(Habit).load_by_id(habit.ref_id)).mark_archived(
                world.domain_context(), JupiterArchivalReason.USER
            )
        )

    result = await _load(world, habit, allow_archived=True)

    assert result.habit.archived
    assert result.stack is not None
    assert result.stack.ref_id == stack.ref_id


async def test_the_streak_is_given_up_to_today(world: World) -> None:
    """The days of the week to come are left out."""
    habit = await a_habit(world)

    result = await _load(world, habit)

    assert [str(mark.date) for mark in result.streak_marks] == ["2026-06-15"]


async def test_the_streak_days_can_be_chosen(world: World) -> None:
    """With the inactive periods that overlap them, archived ones too, in order."""
    habit = await a_habit(world)
    late = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-14"), ADate.from_str("2026-06-15")
    )
    early = await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-15")
    )
    await an_inactive_period(
        world, habit, ADate.from_str("2026-05-01"), ADate.from_str("2026-05-02")
    )

    result = await _load(
        world,
        habit,
        include_streak_marks_earliest_date=ADate.from_str("2026-06-10"),
        include_streak_marks_latest_date=ADate.from_str("2026-06-20"),
    )

    assert sorted(str(mark.date) for mark in result.streak_marks) == [
        "2026-06-15",
        "2026-06-16",
        "2026-06-17",
        "2026-06-18",
        "2026-06-19",
        "2026-06-20",
    ]
    assert [p.ref_id for p in result.streak_inactive_periods] == [
        early.ref_id,
        late.ref_id,
    ]


async def test_the_last_day_is_the_one_it_is_for_the_owner(world: World) -> None:
    """Whoever is looking: a public page has nobody in particular."""
    habit = await a_habit(world)
    await spend_the_evening_in_new_york(world)

    result = await _load(world, habit)

    assert result.streak_mark_latest_date == ADate.from_str("2026-06-30")
    assert result.streak_mark_earliest_date == ADate.from_str("2025-06-30")
