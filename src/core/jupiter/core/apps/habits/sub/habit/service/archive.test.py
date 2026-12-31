"""Tests for the service that archives a habit."""

from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.service.archive import HabitArchiveService
from jupiter.core.apps.habits.sub.habit.use_case.create import HabitCreateUseCase
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    an_inactive_period,
    habit_create_args,
    habit_link,
    inactive_periods_of,
    streak_marks_of,
    what_else_hangs_off,
)
from jupiter.core.apps.habits.testing.dressed_up import a_dressed_up_habit
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _create_habit(world: World) -> EntityId:
    result = await world.execute(HabitCreateUseCase, habit_create_args())
    return result.new_habit.ref_id


async def _archive(world: World, habit_ref_id: EntityId) -> None:
    async with world.uow() as uow:
        habit = await uow.get_for(Habit).load_by_id(habit_ref_id, allow_archived=True)
        await HabitArchiveService().do_it(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            habit,
            JupiterArchivalReason.USER,
        )


async def test_archives_the_habit_and_its_inbox_tasks(world: World) -> None:
    """The tasks a habit generated go with it."""
    habit_ref_id = await _create_habit(world)

    await _archive(world, habit_ref_id)

    async with world.uow() as uow:
        habit = await uow.get_for(Habit).load_by_id(habit_ref_id, allow_archived=True)
        live_tasks = await uow.get(InboxTaskRepository).find_all_for_owner_created_desc(
            allow_archived=False,
            owner=EntityLink.std(NamedEntityTag.HABIT.value, habit_ref_id),
        )
    assert habit.archived
    assert (
        habit.get_archival_reason(JupiterArchivalReason) == JupiterArchivalReason.USER
    )
    assert live_tasks == []


async def test_archiving_twice_changes_nothing(world: World) -> None:
    """An archived habit is left as it is."""
    habit_ref_id = await _create_habit(world)
    await _archive(world, habit_ref_id)
    async with world.uow() as uow:
        before = await uow.get_for(Habit).load_by_id(habit_ref_id, allow_archived=True)

    await _archive(world, habit_ref_id)

    async with world.uow() as uow:
        after = await uow.get_for(Habit).load_by_id(habit_ref_id, allow_archived=True)
    assert after.version == before.version


async def test_all_it_owns_is_archived_with_it(world: World) -> None:
    """Its time blocks, links, note and publishing too, so nobody sees it."""
    habit = await a_dressed_up_habit(world)

    await _archive(world, habit.ref_id)

    hanging = await what_hangs_off(world, habit_link(habit))
    assert all(hanging.values()), hanging
    assert all(all(found) for found in hanging.values()), hanging
    time_blocks = (await what_else_hangs_off(world, habit_link(habit)))["time_blocks"]
    assert time_blocks == [True]


async def test_its_streak_is_kept_and_its_inactive_periods_archived(
    world: World,
) -> None:
    """So that it shows the same when brought back."""
    habit = await a_habit(world)
    await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )
    marks = await streak_marks_of(world, habit)

    await _archive(world, habit.ref_id)

    assert await streak_marks_of(world, habit) == marks
    (period,) = await inactive_periods_of(world, habit)
    assert period.archived
