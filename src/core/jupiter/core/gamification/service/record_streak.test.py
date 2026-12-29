"""Tests for recording what days count in the streaks."""

from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.vacations.testing.builders import a_vacation
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    put_task_in_status,
    store_habit_task,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gamification.service.record_streak import RecordStreakService
from jupiter.core.gamification.testing.builders import (
    a_task,
    do_a_task_on,
    june_run,
    record_streak,
    streak_days_of,
    streaks_of,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.timestamp import Timestamp


async def _fill_in(world: World, *inbox_tasks: InboxTask) -> None:
    user, workspace = await world.user(), await world.workspace()
    async with world.uow() as uow:
        await RecordStreakService().fill_in(
            world.domain_context(), uow, user, workspace, list(inbox_tasks)
        )


async def _a_done_habit_task(world: World) -> InboxTask:
    habit = await a_habit(world)
    now = world.time.get_current_time()
    return await store_habit_task(world, habit.ref_id, at=now, completed_at=now)


async def test_the_first_task_of_a_day_makes_it_count(world: World) -> None:
    """The second adds to the day, but the streak has it already."""
    first = await record_streak(world, await a_task(world))
    second = await record_streak(world, await a_task(world))

    assert first is not None
    assert second is not None
    assert (first.has_new_any_task_day, first.has_new_any_habit_day) == (True, False)
    assert first.streak_overview == await streaks_of(world)
    assert first.streak_overview.any_task.current_run == june_run(1, 15, 15)
    assert not second.has_new_any_task_day
    assert await streak_days_of(world) == {"2026-06-15": (2, 0)}


async def test_a_habit_counts_for_both(world: World) -> None:
    """Also after a task counted for the one."""
    await record_streak(world, await a_task(world))

    result = await record_streak(world, await _a_done_habit_task(world))

    assert result is not None
    assert (result.has_new_any_task_day, result.has_new_any_habit_day) == (False, True)
    assert result.streak_overview.any_habit is not None
    assert result.streak_overview.any_habit.current_run == june_run(1, 15, 15)
    assert await streak_days_of(world) == {"2026-06-15": (2, 1)}


async def test_without_the_habits_feature_there_is_nothing_new_of_them(
    world: World,
) -> None:
    """Their tasks still count as tasks."""
    task = await _a_done_habit_task(world)
    await world.set_workspace_feature(WorkspaceFeature.HABITS, False)

    result = await record_streak(world, task)

    assert result is not None
    assert (result.has_new_any_task_day, result.has_new_any_habit_day) == (True, False)


async def test_a_task_changed_otherwise_records_nothing(world: World) -> None:
    """Whether it is done or not."""
    done = await a_task(world)
    await record_streak(world, done)

    assert await record_streak(world, done) is None
    assert await record_streak(
        world, await a_task(world, InboxTaskStatus.NOT_DONE)
    ) is (None)


async def test_reopening_a_task_takes_it_back_today(world: World) -> None:
    """The day stays while something else is done on it."""
    first, second = await a_task(world), await a_task(world)
    await record_streak(world, first)
    await record_streak(world, second)

    first = await put_task_in_status(world, first, InboxTaskStatus.IN_PROGRESS)
    one_left = await record_streak(world, first)
    second = await put_task_in_status(world, second, InboxTaskStatus.IN_PROGRESS)
    none_left = await record_streak(world, second)

    assert one_left is not None
    assert none_left is not None
    assert one_left.streak_overview.any_task.current_run == june_run(1, 15, 15)
    assert none_left.streak_overview.any_task.current_run is None
    assert none_left.streak_overview.any_task.best_run is None
    assert not none_left.has_new_any_task_day
    assert await streak_days_of(world) == {}


async def test_reopening_a_task_later_leaves_the_day_it_was_done(
    world: World,
) -> None:
    """The past does not change."""
    task = await a_task(world)
    await record_streak(world, task)
    world.time.advance(days=1)

    task = await put_task_in_status(world, task, InboxTaskStatus.IN_PROGRESS)

    assert await record_streak(world, task) is None
    assert await streak_days_of(world) == {"2026-06-15": (1, 0)}


async def test_the_day_is_the_one_of_the_user(world: World) -> None:
    """Half past midnight in London is the next day."""
    world.time.set(Timestamp.from_components(2026, 6, 15, 23, 30))

    await record_streak(world, await a_task(world))

    assert await streak_days_of(world) == {"2026-06-16": (1, 0)}


async def test_the_best_run_is_kept_when_a_new_one_starts(world: World) -> None:
    """After a missed day."""
    await do_a_task_on(world, 15, 16, 17, 19)

    streak = (await streaks_of(world)).any_task

    assert streak.current_run == june_run(1, 19, 19)
    assert streak.best_run == june_run(3, 15, 17)


async def test_filling_in_adds_what_is_missing(world: World) -> None:
    """On the days the tasks were done, next to what was recorded."""
    early = await a_task(world)
    world.time.advance(days=1)
    late, open_one = await a_task(world), await a_task(world, InboxTaskStatus.BLOCKED)
    await record_streak(world, await a_task(world))
    world.time.advance(days=1)

    await _fill_in(world, early, late, open_one)
    await _fill_in(world, early, late, open_one)

    assert await streak_days_of(world) == {"2026-06-15": (1, 0), "2026-06-16": (2, 0)}
    assert (await streaks_of(world)).any_task.current_run == june_run(2, 15, 16)


async def test_filling_in_finds_vacations_added_later(world: World) -> None:
    """Even with no task missing, and also when there is none at all."""
    await _fill_in(world)
    assert (await streaks_of(world)).any_task.last_run is None
    await do_a_task_on(world, 15, 18)
    await a_vacation(world, "Lisbon", "2026-06-16", "2026-06-17")

    await _fill_in(world)

    assert (await streaks_of(world)).any_task.current_run == june_run(2, 15, 18)
