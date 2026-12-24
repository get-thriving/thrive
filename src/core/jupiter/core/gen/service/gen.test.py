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
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_todo_task
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gen.log import GenLog
from jupiter.core.gen.log_entry import GenLogEntry, GenLogEntryRepository
from jupiter.core.gen.service.gen import GenService, _timeline_of
from jupiter.core.push_integrations.sub.email.task import EmailTask
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    an_email_task,
    inbox_tasks_of,
    with_push_integrations,
)
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def _gen(
    world: World,
    *targets: SyncTarget,
    gen_even_if_not_modified: bool = False,
    period: list[RecurringTaskPeriod] | None = None,
    filter_aspect_ref_ids: list[EntityId] | None = None,
    filter_habit_ref_ids: list[EntityId] | None = None,
    filter_slack_task_ref_ids: list[EntityId] | None = None,
    filter_email_task_ref_ids: list[EntityId] | None = None,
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
        filter_slack_task_ref_ids=filter_slack_task_ref_ids,
        filter_email_task_ref_ids=filter_email_task_ref_ids,
    )
    async with world.uow() as uow:
        log = await uow.get_for(GenLog).load_by_parent(world.workspace_ref_id)
        [entry] = await uow.get(GenLogEntryRepository).find_last(log.ref_id, 1)
    return entry


async def _new_subject(world: World, task: EmailTask, subject: str) -> None:
    """Change an email task as the integration would, with no inbox task redone."""
    world.time.advance(minutes=1)
    async with world.uow() as uow:
        await uow.get_for(EmailTask).save(
            task.update(
                world.domain_context(),
                from_address=UpdateAction.do_nothing(),
                from_name=UpdateAction.do_nothing(),
                to_address=UpdateAction.do_nothing(),
                subject=UpdateAction.change_to(subject),
                body=UpdateAction.do_nothing(),
                generation_extra_info=UpdateAction.do_nothing(),
                scheduling_params=UpdateAction.do_nothing(),
            )
        )


async def _new_message(world: World, task: SlackTask, message: str) -> None:
    """Change a Slack task as the integration would, with no inbox task redone."""
    world.time.advance(minutes=1)
    async with world.uow() as uow:
        await uow.get_for(SlackTask).save(
            task.update(
                world.domain_context(),
                user=UpdateAction.do_nothing(),
                channel=UpdateAction.do_nothing(),
                message=UpdateAction.change_to(message),
                generation_extra_info=UpdateAction.do_nothing(),
                scheduling_params=UpdateAction.do_nothing(),
            )
        )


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


async def test_email_tasks_need_their_feature(world: World) -> None:
    """As a target, and as a filter."""
    with pytest.raises(UnavailableForContextError, match="email-tasks"):
        await _gen(world, SyncTarget.EMAIL_TASKS)
    with pytest.raises(UnavailableForContextError, match="email-tasks"):
        await _gen(world, SyncTarget.HABITS, filter_email_task_ref_ids=[])
    with pytest.raises(UnavailableForContextError, match="slack-tasks"):
        await _gen(world, SyncTarget.HABITS, filter_slack_task_ref_ids=[])


async def test_an_email_task_gets_an_inbox_task_that_says_what_it_is(
    world: World,
) -> None:
    """Who wrote, to whom and about what, and the task is marked as used."""
    await with_push_integrations(world)
    task = await an_email_task(world, "Lunch on Friday?", generated=False)

    entry = await _gen(world, SyncTarget.EMAIL_TASKS)

    [inbox_task] = await inbox_tasks_of(world, task)
    assert [r.ref_id for r in entry.entity_created_records] == [inbox_task.ref_id]
    assert str(inbox_task.name).startswith(f"Respond to {task.from_name}'s")
    assert str(task.to_address) in str(inbox_task.name)
    assert inbox_task.notes is not None
    assert "**subject**: Lunch on Friday?" in inbox_task.notes
    async with world.uow() as uow:
        stored = await uow.get_for(EmailTask).load_by_id(task.ref_id)
    assert stored.has_generated_task


async def test_a_slack_task_gets_an_inbox_task_that_says_what_it_is(
    world: World,
) -> None:
    """Who wrote, where, and what."""
    await with_push_integrations(world)
    task = await a_slack_task(world, "Can you review the plan?", generated=False)

    entry = await _gen(world, SyncTarget.SLACK_TASKS)

    [inbox_task] = await inbox_tasks_of(world, task)
    assert [r.ref_id for r in entry.entity_created_records] == [inbox_task.ref_id]
    assert str(inbox_task.name).startswith(f"Respond to {task.user}")
    assert inbox_task.notes is not None
    assert "**message**: Can you review the plan?" in inbox_task.notes
    async with world.uow() as uow:
        stored = await uow.get_for(SlackTask).load_by_id(task.ref_id)
    assert stored.has_generated_task


async def test_a_changed_email_task_redoes_its_inbox_task(world: World) -> None:
    """Only once it changed, or when asked; never a second one."""
    await with_push_integrations(world)
    task = await an_email_task(world, "Lunch on Friday?")
    [inbox_task] = await inbox_tasks_of(world, task)

    untouched = await _gen(world, SyncTarget.EMAIL_TASKS)
    assert untouched.entity_created_records == []
    assert untouched.entity_updated_records == []

    async with world.uow() as uow:
        task = await uow.get_for(EmailTask).load_by_id(task.ref_id)
    await _new_subject(world, task, "Dinner instead?")
    redone = await _gen(world, SyncTarget.EMAIL_TASKS)

    [again] = await inbox_tasks_of(world, task)
    assert again.ref_id == inbox_task.ref_id
    assert [r.ref_id for r in redone.entity_updated_records] == [inbox_task.ref_id]
    assert again.notes is not None
    assert "**subject**: Dinner instead?" in again.notes

    forced = await _gen(world, SyncTarget.EMAIL_TASKS, gen_even_if_not_modified=True)
    assert [r.ref_id for r in forced.entity_updated_records] == [inbox_task.ref_id]
    assert forced.entity_created_records == []


async def test_a_changed_slack_task_redoes_its_inbox_task(world: World) -> None:
    """Only once it changed."""
    await with_push_integrations(world)
    task = await a_slack_task(world, "Can you review the plan?")
    [inbox_task] = await inbox_tasks_of(world, task)

    async with world.uow() as uow:
        task = await uow.get_for(SlackTask).load_by_id(task.ref_id)
    await _new_message(world, task, "Never mind, it is done")
    redone = await _gen(world, SyncTarget.SLACK_TASKS)

    [again] = await inbox_tasks_of(world, task)
    assert again.ref_id == inbox_task.ref_id
    assert [r.ref_id for r in redone.entity_updated_records] == [inbox_task.ref_id]
    assert again.notes is not None
    assert "**message**: Never mind, it is done" in again.notes


async def test_only_the_email_and_slack_tasks_asked_for_are_made(
    world: World,
) -> None:
    """The rest wait."""
    await with_push_integrations(world)
    email_asked = await an_email_task(world, "Asked", generated=False)
    email_left = await an_email_task(world, "Left", generated=False)
    slack_asked = await a_slack_task(world, "Asked", generated=False)
    slack_left = await a_slack_task(world, "Left", generated=False)

    await _gen(
        world,
        SyncTarget.EMAIL_TASKS,
        SyncTarget.SLACK_TASKS,
        filter_email_task_ref_ids=[email_asked.ref_id],
        filter_slack_task_ref_ids=[slack_asked.ref_id],
    )

    assert len(await inbox_tasks_of(world, email_asked)) == 1
    assert await inbox_tasks_of(world, email_left) == []
    assert len(await inbox_tasks_of(world, slack_asked)) == 1
    assert await inbox_tasks_of(world, slack_left) == []


async def test_email_and_slack_tasks_wait_for_their_target(world: World) -> None:
    """Generating something else leaves them be."""
    await with_push_integrations(world)
    email = await an_email_task(world, generated=False)
    slack = await a_slack_task(world, generated=False)

    await _gen(world, SyncTarget.HABITS)

    assert await inbox_tasks_of(world, email) == []
    assert await inbox_tasks_of(world, slack) == []


async def test_a_task_not_made_by_the_generator_has_no_timeline(world: World) -> None:
    """Only generated tasks are matched by their timeline."""
    task = await a_todo_task(world)

    with pytest.raises(Exception, match="has a recurring timeline"):
        _timeline_of(task)
