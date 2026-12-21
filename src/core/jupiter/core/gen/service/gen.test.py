"""Tests for generating the tasks of a workspace."""

import pytest
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.apps.chores.testing.builders import tasks_of as chore_tasks_of
from jupiter.core.apps.habits.testing.builders import a_habit, tasks_of
from jupiter.core.apps.life_plan.sub.aspects.use_case.archive import (
    AspectArchiveArgs,
    AspectArchiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import an_aspect
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gen.log import GenLog
from jupiter.core.gen.log_entry import GenLogEntry, GenLogEntryRepository
from jupiter.core.gen.service.gen import GenService
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.use_case import UnavailableForContextError


async def _gen(
    world: World,
    *targets: SyncTarget,
    gen_even_if_not_modified: bool = False,
    period: list[RecurringTaskPeriod] | None = None,
    filter_aspect_ref_ids: list[EntityId] | None = None,
    filter_habit_ref_ids: list[EntityId] | None = None,
) -> GenLogEntry:
    await GenService(world.ports.domain_storage_engine, concept_registry()).do_it(
        world.domain_context(),
        NoOpProgressReporter(),
        await world.user(),
        await world.workspace(),
        gen_even_if_not_modified=gen_even_if_not_modified,
        today=world.time.get_current_date(),
        gen_targets=list(targets),
        period=period,
        filter_aspect_ref_ids=filter_aspect_ref_ids,
        filter_habit_ref_ids=filter_habit_ref_ids,
    )
    async with world.uow() as uow:
        log = await uow.get_for(GenLog).load_by_parent(world.workspace_ref_id)
        [entry] = await uow.get(GenLogEntryRepository).find_last(log.ref_id, 1)
    return entry


async def _drop(world: World, task: InboxTask) -> None:
    async with world.uow() as uow:
        await InboxTaskRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), task
        )


async def test_a_missing_task_is_made_again(world: World) -> None:
    """For the period the day is in, and logged."""
    habit = await a_habit(world)
    [task] = await tasks_of(world, habit)
    await _drop(world, task)

    entry = await _gen(world, SyncTarget.HABITS)

    [again] = await tasks_of(world, habit)
    assert again.recurring_timeline == task.recurring_timeline
    assert [r.ref_id for r in entry.entity_created_records] == [again.ref_id]
    assert entry.entity_updated_records == []
    assert not entry.opened


async def test_a_task_is_redone_only_when_its_owner_changed_or_when_asked(
    world: World,
) -> None:
    """Otherwise it is left as it is."""
    habit = await a_habit(world)
    [task] = await tasks_of(world, habit)

    untouched = await _gen(world, SyncTarget.HABITS)
    redone = await _gen(world, SyncTarget.HABITS, gen_even_if_not_modified=True)

    assert untouched.entity_created_records == []
    assert untouched.entity_updated_records == []
    assert [r.ref_id for r in redone.entity_updated_records] == [task.ref_id]
    assert [t.ref_id for t in await tasks_of(world, habit)] == [task.ref_id]


async def test_only_the_periods_and_habits_asked_for_are_made(world: World) -> None:
    """The rest wait."""
    weekly = await a_habit(world, "Run")
    monthly = await a_habit(world, "Read", period=RecurringTaskPeriod.MONTHLY)
    other = await a_habit(world, "Swim")
    for habit in (weekly, monthly, other):
        for task in await tasks_of(world, habit):
            await _drop(world, task)

    await _gen(
        world,
        SyncTarget.HABITS,
        period=[RecurringTaskPeriod.WEEKLY],
        filter_habit_ref_ids=[weekly.ref_id, monthly.ref_id],
    )

    assert len(await tasks_of(world, weekly)) == 1
    assert await tasks_of(world, monthly) == []
    assert await tasks_of(world, other) == []


async def test_only_the_aspects_asked_for_are_made(world: World) -> None:
    """None at all when those asked for are gone."""
    health = await an_aspect(world, "Health")
    gone = await an_aspect(world, "Old")
    in_health = await a_habit(world, "Run", aspect_ref_id=health.ref_id)
    elsewhere = await a_chore(world)
    for task in await tasks_of(world, in_health):
        await _drop(world, task)
    for task in await chore_tasks_of(world, elsewhere):
        await _drop(world, task)
    await world.execute(AspectArchiveUseCase, AspectArchiveArgs(ref_id=gone.ref_id))

    await _gen(
        world,
        SyncTarget.HABITS,
        SyncTarget.CHORES,
        filter_aspect_ref_ids=[gone.ref_id],
    )
    assert await tasks_of(world, in_health) == []
    assert await chore_tasks_of(world, elsewhere) == []

    await _gen(
        world,
        SyncTarget.HABITS,
        SyncTarget.CHORES,
        filter_aspect_ref_ids=[health.ref_id],
    )
    assert len(await tasks_of(world, in_health)) == 1
    assert await chore_tasks_of(world, elsewhere) == []


async def test_a_chore_gets_its_task(world: World) -> None:
    """Like a habit."""
    chore = await a_chore(world)
    [task] = await chore_tasks_of(world, chore)
    await _drop(world, task)

    entry = await _gen(world, SyncTarget.CHORES)

    [again] = await chore_tasks_of(world, chore)
    assert [r.ref_id for r in entry.entity_created_records] == [again.ref_id]


async def test_targets_and_filters_need_their_features(world: World) -> None:
    """Of the workspace."""
    with pytest.raises(UnavailableForContextError, match="slack-tasks"):
        await _gen(world, SyncTarget.SLACK_TASKS)

    await world.set_workspace_feature(WorkspaceFeature.HABITS, False)
    with pytest.raises(UnavailableForContextError):
        await _gen(world, SyncTarget.CHORES, filter_habit_ref_ids=[])
