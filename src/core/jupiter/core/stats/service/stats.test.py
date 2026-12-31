"""Tests for computing the stats of a workspace."""

from jupiter.core.apps.big_plans.stats import BigPlanStatsRepository
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import put_in_status
from jupiter.core.apps.habits.repeats_strategy import HabitRepeatsStrategy
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    streak_marks_of,
    tasks_of,
)
from jupiter.core.apps.journals.stats import JournalStatsRepository
from jupiter.core.apps.journals.testing.builders import a_journal
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_big_plan_task,
    put_task_in_status,
)
from jupiter.core.features import UserFeature
from jupiter.core.gamification.testing.builders import streak_days_of
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.stats.log import StatsLog
from jupiter.core.stats.log_entry import StatsLogEntry, StatsLogEntryRepository
from jupiter.core.stats.service.stats import StatsService
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _stats(
    world: World,
    *targets: SyncTarget,
    filter_big_plan_ref_ids: list[EntityId] | None = None,
    filter_journal_ref_ids: list[EntityId] | None = None,
) -> StatsLogEntry:
    await StatsService(world.ports.domain_storage_engine).do_it(
        world.domain_context(),
        NoOpProgressReporter(),
        await world.user(),
        await world.workspace(),
        world.time.get_current_date(),
        list(targets),
        filter_big_plan_ref_ids=filter_big_plan_ref_ids,
        filter_journal_ref_ids=filter_journal_ref_ids,
    )
    async with world.uow() as uow:
        log = await uow.get_for(StatsLog).load_by_parent(world.workspace_ref_id)
        [entry] = await uow.get(StatsLogEntryRepository).find_last(log.ref_id, 1)
    return entry


async def test_the_streaks_of_habits_are_recorded(world: World) -> None:
    """From the status of their tasks, on each day of the task's week."""
    habit = await a_habit(world)
    [task] = await tasks_of(world, habit)
    await put_task_in_status(world, task, InboxTaskStatus.DONE)

    entry = await _stats(world, SyncTarget.HABITS)

    marks = await streak_marks_of(world, habit)
    assert len(marks) == 7
    assert all(mark.statuses == {task.ref_id: InboxTaskStatus.DONE} for mark in marks)
    assert [(r.entity_tag, r.ref_id) for r in entry.entity_records] == [
        (NamedEntityTag.HABIT, habit.ref_id)
    ]
    assert not entry.opened


async def test_big_plans_count_their_tasks_again(world: World) -> None:
    """Even one whose stats went missing; only those asked for."""
    big_plan = await a_big_plan(world)
    other = await a_big_plan(world)
    done = await a_big_plan_task(world, big_plan)
    await a_big_plan_task(world, big_plan)
    await put_task_in_status(world, done, InboxTaskStatus.DONE)
    async with world.uow() as uow:
        await uow.get(BigPlanStatsRepository).remove(big_plan.ref_id)

    entry = await _stats(
        world, SyncTarget.BIG_PLANS, filter_big_plan_ref_ids=[big_plan.ref_id]
    )

    async with world.uow() as uow:
        stats = await uow.get(BigPlanStatsRepository).load_by_key_optional(
            big_plan.ref_id
        )
    assert stats is not None
    assert (stats.all_inbox_tasks_cnt, stats.completed_inbox_tasks_cnt) == (2, 1)
    assert [r.ref_id for r in entry.entity_records] == [big_plan.ref_id]
    assert entry.filter_big_plan_ref_ids == [big_plan.ref_id]
    assert other.ref_id not in [r.ref_id for r in entry.entity_records]


async def test_journals_get_their_report(world: World) -> None:
    """Of the period they are for."""
    journal = await a_journal(world)

    entry = await _stats(world, SyncTarget.JOURNALS)

    async with world.uow() as uow:
        stats = await uow.get(JournalStatsRepository).load_by_key_optional(
            journal.ref_id
        )
    assert stats is not None
    assert stats.report.period == journal.period
    assert journal.ref_id in [r.ref_id for r in entry.entity_records]


async def test_nothing_is_computed_for_targets_not_asked_for(world: World) -> None:
    """The run is still logged."""
    await a_habit(world)

    entry = await _stats(world)

    assert entry.entity_records == []
    assert entry.stats_targets == []
    assert not entry.opened


async def test_a_journal_missing_its_stats_gets_them_again(world: World) -> None:
    """Rather than failing the run."""
    journal = await a_journal(world)
    async with world.uow() as uow:
        await uow.get(JournalStatsRepository).remove(journal.ref_id)

    await _stats(world, SyncTarget.JOURNALS)

    async with world.uow() as uow:
        stats = await uow.get(JournalStatsRepository).load_by_key_optional(
            journal.ref_id
        )
    assert stats is not None


async def test_what_was_finished_before_gamification_is_scored_once(
    world: World,
) -> None:
    """Tasks and big plans of the last year; a second run finds them scored."""
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)
    await put_task_in_status(world, task, InboxTaskStatus.DONE)
    await put_in_status(world, big_plan, BigPlanStatus.DONE)
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )

    first = await _stats(world, SyncTarget.GAMIFICATION)
    second = await _stats(world, SyncTarget.GAMIFICATION)

    assert {r.ref_id for r in first.entity_records} >= {big_plan.ref_id}
    assert second.entity_records == []
    assert await streak_days_of(world) == {"2026-06-15": (1, 0)}


async def test_only_the_journals_asked_for_get_their_report(world: World) -> None:
    """The rest are left as they are."""
    journal = await a_journal(world)

    entry = await _stats(
        world, SyncTarget.JOURNALS, filter_journal_ref_ids=[journal.ref_id]
    )

    assert [r.ref_id for r in entry.entity_records] == [journal.ref_id]


async def test_big_plans_with_stats_have_them_counted_again(world: World) -> None:
    """In place; a habit with more tasks than one has all of them counted."""
    big_plan = await a_big_plan(world)
    await a_big_plan_task(world, big_plan)
    habit = await a_habit(
        world,
        repeats_strategy=HabitRepeatsStrategy.ALL_SAME,
        repeats_in_period_count=2,
    )
    tasks = await tasks_of(world, habit)
    await _stats(world, SyncTarget.BIG_PLANS)

    await _stats(world, SyncTarget.BIG_PLANS, SyncTarget.HABITS)

    async with world.uow() as uow:
        stats = await uow.get(BigPlanStatsRepository).load_by_key_optional(
            big_plan.ref_id
        )
    assert stats is not None
    assert stats.all_inbox_tasks_cnt == 1
    assert len(tasks) == 2
