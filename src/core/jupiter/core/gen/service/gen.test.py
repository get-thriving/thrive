"""Tests for generating the tasks of a workspace."""

import dataclasses
from typing import Any

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.testing.builders import a_chore, update_chore
from jupiter.core.apps.chores.testing.builders import tasks_of as chore_tasks_of
from jupiter.core.apps.habits.repeats_strategy import HabitRepeatsStrategy
from jupiter.core.apps.habits.sub.habit.name import HabitName
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.testing.builders import a_habit, tasks_of, update_habit
from jupiter.core.apps.journals.collection import JournalCollection
from jupiter.core.apps.life_plan.eval_approach import LifePlanEvalApproach
from jupiter.core.apps.life_plan.sub.aspects.use_case.archive import (
    AspectArchiveArgs,
    AspectArchiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    an_aspect,
    change_eval_settings,
    eval_tasks_of,
)
from jupiter.core.apps.metrics.name import MetricName
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.testing.builders import a_metric, metric_link
from jupiter.core.apps.metrics.use_case.update import (
    MetricUpdateArgs,
    MetricUpdateUseCase,
)
from jupiter.core.apps.prm.sub.person.use_case.archive import (
    PersonArchiveArgs,
    PersonArchiveUseCase,
)
from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.apps.prm.sub.person.sub.occasion.use_case.update import (
    OccasionUpdateArgs,
    OccasionUpdateUseCase,
)
from jupiter.core.apps.prm.sub.person.use_case.update import (
    PersonUpdateArgs,
    PersonUpdateUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    blocks_of,
    load_occasion,
    load_person,
    occasion_link,
    person_link,
    regen,
)
from jupiter.core.apps.prm.testing.builders import tasks_of as person_tasks_of
from jupiter.core.apps.time_plans.domain import TimePlanDomain
from jupiter.core.apps.time_plans.testing.builders import a_time_plan
from jupiter.core.apps.vacations.testing.builders import a_vacation
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.recurring_task_skip_rule import RecurringTaskSkipRule
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.use_case.update import (
    ContactUpdateArgs,
    ContactUpdateUseCase,
)
from jupiter.core.common.sub.contacts.sub.link.root import ContactLinkRepository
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
from jupiter.framework.base.adate import ADate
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
    filter_chore_ref_ids: list[EntityId] | None = None,
    filter_metric_ref_ids: list[EntityId] | None = None,
    filter_person_ref_ids: list[EntityId] | None = None,
    progress_reporter: NoOpProgressReporter | None = None,
) -> GenLogEntry:
    await GenService(world.ports.domain_storage_engine, concept_registry()).do_it(
        world.domain_context(),
        progress_reporter or NoOpProgressReporter(),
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
        filter_chore_ref_ids=filter_chore_ref_ids,
        filter_metric_ref_ids=filter_metric_ref_ids,
        filter_person_ref_ids=filter_person_ref_ids,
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

    reporter = NoOpProgressReporter()
    entry = await _gen(world, SyncTarget.EMAIL_TASKS, progress_reporter=reporter)

    [inbox_task] = await inbox_tasks_of(world, task)
    assert [r.ref_id for r in entry.entity_created_records] == [inbox_task.ref_id]
    assert str(inbox_task.name).startswith(f"Respond to {task.from_name}'s")
    assert str(task.to_address) in str(inbox_task.name)
    assert inbox_task.notes is not None
    assert "**subject**: Lunch on Friday?" in inbox_task.notes
    async with world.uow() as uow:
        stored = await uow.get_for(EmailTask).load_by_id(task.ref_id)
    assert stored.has_generated_task
    assert [e.ref_id for e in reporter.updated_entities] == [task.ref_id]


async def test_a_slack_task_gets_an_inbox_task_that_says_what_it_is(
    world: World,
) -> None:
    """Who wrote, where, and what, and the task is marked as used."""
    await with_push_integrations(world)
    task = await a_slack_task(world, "Can you review the plan?", generated=False)

    reporter = NoOpProgressReporter()
    entry = await _gen(world, SyncTarget.SLACK_TASKS, progress_reporter=reporter)

    [inbox_task] = await inbox_tasks_of(world, task)
    assert [r.ref_id for r in entry.entity_created_records] == [inbox_task.ref_id]
    assert str(inbox_task.name).startswith(f"Respond to {task.user}")
    assert inbox_task.notes is not None
    assert "**message**: Can you review the plan?" in inbox_task.notes
    async with world.uow() as uow:
        stored = await uow.get_for(SlackTask).load_by_id(task.ref_id)
    assert stored.has_generated_task
    assert [e.ref_id for e in reporter.updated_entities] == [task.ref_id]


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


@pytest.mark.parametrize(
    ("feature", "the_filter"),
    [
        (WorkspaceFeature.LIFE_PLAN, "filter_aspect_ref_ids"),
        (WorkspaceFeature.CHORES, "filter_chore_ref_ids"),
        (WorkspaceFeature.METRICS, "filter_metric_ref_ids"),
        (WorkspaceFeature.PRM, "filter_person_ref_ids"),
    ],
)
async def test_each_filter_needs_its_feature(
    world: World, feature: WorkspaceFeature, the_filter: str
) -> None:
    """A workspace without it can't be asked to filter by it."""
    await world.set_workspace_feature(feature, False)

    filters: dict[str, Any] = {the_filter: []}
    with pytest.raises(UnavailableForContextError):
        await _gen(world, SyncTarget.HABITS, **filters)


async def test_the_working_mem_cleanup_is_redone_only_when_asked(
    world: World,
) -> None:
    """Made once, then left alone."""
    made = await _gen(world, SyncTarget.WORKING_MEM)
    untouched = await _gen(world, SyncTarget.WORKING_MEM)
    redone = await _gen(world, SyncTarget.WORKING_MEM, gen_even_if_not_modified=True)

    assert len(made.entity_created_records) == 1
    assert untouched.entity_created_records == untouched.entity_updated_records == []
    assert [r.ref_id for r in redone.entity_updated_records] == [
        r.ref_id for r in made.entity_created_records
    ]


@pytest.mark.parametrize("target", [SyncTarget.TIME_PLANS, SyncTarget.JOURNALS])
async def test_plans_and_journals_are_redone_only_when_asked(
    world: World, target: SyncTarget
) -> None:
    """With their tasks; left alone otherwise."""
    made = await _gen(world, target)
    untouched = await _gen(world, target)
    redone = await _gen(world, target, gen_even_if_not_modified=True)

    assert made.entity_created_records != []
    assert untouched.entity_created_records == untouched.entity_updated_records == []
    assert {r.ref_id for r in redone.entity_updated_records} == {
        r.ref_id for r in made.entity_created_records
    }


@pytest.mark.parametrize("target", [SyncTarget.TIME_PLANS, SyncTarget.JOURNALS])
async def test_a_task_changed_since_the_settings_is_left_alone(
    world: World, target: SyncTarget
) -> None:
    """The plan or journal follows the new settings; its task was changed later."""
    await _gen(world, target)
    now = world.time.get_current_time()
    async with world.uow() as uow:
        domain: TimePlanDomain | JournalCollection = (
            await uow.get_for(TimePlanDomain).load_by_parent(world.workspace_ref_id)
            if target == SyncTarget.TIME_PLANS
            else await uow.get_for(JournalCollection).load_by_parent(
                world.workspace_ref_id
            )
        )
        await uow.get_for(type(domain)).save(
            dataclasses.replace(domain, last_modified_time=now.add_minutes(1))
        )
        # The planning or writing tasks are all the tasks there are.
        tasks = await uow.get_for(InboxTask).find_all_generic(
            parent_ref_id=None, allow_archived=False
        )
        for task in tasks:
            await uow.get_for(InboxTask).save(
                dataclasses.replace(task, last_modified_time=now.add_minutes(2))
            )
        task_ref_ids = {task.ref_id for task in tasks}

    again = await _gen(world, target)

    assert task_ref_ids != set()
    assert {str(r.entity_tag) for r in again.entity_updated_records} == {
        "TimePlan" if target == SyncTarget.TIME_PLANS else "Journal"
    }


async def test_the_life_plan_evals_are_redone_only_when_asked(world: World) -> None:
    """Once a period, for the periods asked for."""
    await change_eval_settings(
        world,
        eval_approach=LifePlanEvalApproach.TASK,
        eval_periods=[RecurringTaskPeriod.MONTHLY],
        eval_task_eisen=Eisen.IMPORTANT,
        eval_task_difficulty=Difficulty.HARD,
        eval_task_generation_in_advance_days={RecurringTaskPeriod.MONTHLY: 7},
    )
    [task] = await eval_tasks_of(world)

    elsewhere = await _gen(
        world, SyncTarget.LIFE_PLAN_EVAL, period=[RecurringTaskPeriod.YEARLY]
    )
    untouched = await _gen(world, SyncTarget.LIFE_PLAN_EVAL)
    redone = await _gen(world, SyncTarget.LIFE_PLAN_EVAL, gen_even_if_not_modified=True)

    assert elsewhere.entity_updated_records == []
    assert untouched.entity_updated_records == []
    assert [r.ref_id for r in redone.entity_updated_records] == [task.ref_id]


async def test_a_metric_collection_is_redone_only_when_asked(world: World) -> None:
    """For its own period."""
    await a_metric(
        world,
        collection_period=RecurringTaskPeriod.WEEKLY,
        collection_eisen=Eisen.REGULAR,
        collection_difficulty=Difficulty.EASY,
    )

    made = await _gen(world, SyncTarget.METRICS)
    elsewhere = await _gen(
        world,
        SyncTarget.METRICS,
        period=[RecurringTaskPeriod.DAILY],
        gen_even_if_not_modified=True,
    )
    untouched = await _gen(world, SyncTarget.METRICS)
    redone = await _gen(world, SyncTarget.METRICS, gen_even_if_not_modified=True)

    assert made.entity_created_records == made.entity_updated_records == []
    assert elsewhere.entity_updated_records == []
    assert untouched.entity_updated_records == []
    assert len(redone.entity_updated_records) == 1


async def test_a_person_and_their_occasion_are_redone_only_when_asked(
    world: World,
) -> None:
    """The catch up, the occasion's task and its blocks."""
    person = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    await an_occasion(world, person, day=20, month=6)
    await _gen(world, SyncTarget.PERSONS)

    elsewhere = await _gen(
        world,
        SyncTarget.PERSONS,
        period=[RecurringTaskPeriod.DAILY],
        filter_person_ref_ids=[person.ref_id],
    )
    untouched = await _gen(world, SyncTarget.PERSONS)
    redone = await _gen(world, SyncTarget.PERSONS, gen_even_if_not_modified=True)

    assert elsewhere.entity_created_records == elsewhere.entity_updated_records == []
    assert untouched.entity_created_records == untouched.entity_updated_records == []
    assert len(redone.entity_updated_records) > 2


async def test_a_filter_of_persons_who_are_gone_gets_nothing(world: World) -> None:
    """Not even for the other persons' occasions."""
    gone = await a_person(world, "Ada Lovelace")
    await world.execute(PersonArchiveUseCase, PersonArchiveArgs(ref_id=gone.ref_id))
    grace = await a_person(world)
    await an_occasion(world, grace, day=20, month=6)
    for task in await person_tasks_of(world, person_link(grace)):
        await _drop(world, task)

    entry = await _gen(
        world,
        SyncTarget.PERSONS,
        gen_even_if_not_modified=True,
        filter_person_ref_ids=[gone.ref_id],
    )

    assert entry.entity_created_records == entry.entity_updated_records == []


async def test_a_plan_made_by_hand_is_left_to_its_maker(world: World) -> None:
    """No plan nor planning task is made for its period."""
    await a_time_plan(world)

    entry = await _gen(
        world, SyncTarget.TIME_PLANS, period=[RecurringTaskPeriod.WEEKLY]
    )

    assert entry.entity_created_records == entry.entity_updated_records == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"start_at_date": ADate.from_str("2026-09-01")},
        {"skip_rule": RecurringTaskSkipRule.do_custom_weekly_rel_yearly([1])},
    ],
)
async def test_a_chore_out_of_its_time_gets_no_task(
    world: World, overrides: dict[str, Any]
) -> None:
    """Not yet started, or skipping this week."""
    chore = await a_chore(world, **overrides)

    await _gen(world, SyncTarget.CHORES, gen_even_if_not_modified=True)

    assert await chore_tasks_of(world, chore) == []


async def test_a_chore_waits_out_a_vacation_unless_it_must_be_done(
    world: World,
) -> None:
    """It is done on vacation too then."""
    await a_vacation(world, start_date="2026-06-14", end_date="2026-06-28")
    optional = await a_chore(world, "Water the plants")
    must = await a_chore(world, "Feed the cat", must_do=True)

    await _gen(world, SyncTarget.CHORES)
    elsewhere = await _gen(
        world,
        SyncTarget.CHORES,
        period=[RecurringTaskPeriod.DAILY],
        filter_chore_ref_ids=[must.ref_id],
    )

    assert await chore_tasks_of(world, optional) == []
    assert len(await chore_tasks_of(world, must)) == 1
    assert elsewhere.entity_created_records == []


async def test_without_vacations_a_chore_gets_its_task_while_away(
    world: World,
) -> None:
    """There is nothing to wait out."""
    await a_vacation(world, start_date="2026-06-14", end_date="2026-06-28")
    chore = await a_chore(world, "Water the plants")
    await world.set_workspace_feature(WorkspaceFeature.VACATIONS, False)

    await _gen(world, SyncTarget.CHORES)

    assert len(await chore_tasks_of(world, chore)) == 1


async def _reload(world: World, habit: Habit) -> Habit:
    async with world.uow() as uow:
        return await uow.get_for(Habit).load_by_id(habit.ref_id)


async def _rename(world: World, habit: Habit, name: str) -> Habit:
    """Change a habit as its update does: the habit alone, its tasks left behind."""
    world.time.advance(minutes=1)
    async with world.uow() as uow:
        return await uow.get_for(Habit).save(update_habit(habit, name=HabitName(name)))


async def test_a_pending_habit_is_synced_and_its_task_takes_the_change(
    world: World,
) -> None:
    """Even a task changed after the habit was: the habit is what is pending."""
    habit = await a_habit(world)
    [task] = await tasks_of(world, habit)
    pending = await _rename(world, habit, "Read two books")
    assert pending.is_sync_pending
    world.time.advance(minutes=1)
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            dataclasses.replace(
                task, last_modified_time=world.domain_context().action_timestamp
            )
        )

    entry = await _gen(world, SyncTarget.HABITS)

    [redone] = await tasks_of(world, habit)
    assert "Read two books" in str(redone.name)
    assert [r.ref_id for r in entry.entity_updated_records] == [task.ref_id]
    synced = await _reload(world, habit)
    assert not synced.is_sync_pending
    assert synced.synced.name == HabitName("Read two books")


async def test_a_habit_changed_while_the_gen_ran_stays_pending(world: World) -> None:
    """Its tasks were made from what it was before, so it is not synced."""
    habit = await a_habit(world)
    loaded_by_the_gen = await _rename(world, habit, "Read two books")
    await _rename(world, loaded_by_the_gen, "Read three books")

    await GenService(
        world.ports.domain_storage_engine, concept_registry()
    )._mark_habit_synced(world.domain_context(), loaded_by_the_gen)

    after = await _reload(world, habit)
    assert after.is_sync_pending
    assert after.synced.name == HabitName("Read a book")


async def test_a_suspended_habit_gets_no_task_but_is_synced(world: World) -> None:
    """There is nothing of it to catch up: when it is back, its tasks are new."""
    habit = await a_habit(world)
    [task] = await tasks_of(world, habit)
    await _drop(world, task)
    world.time.advance(minutes=1)
    async with world.uow() as uow:
        await uow.get_for(Habit).save(
            update_habit(habit, name=HabitName("Read two books"), suspended=True)
        )

    await _gen(world, SyncTarget.HABITS)

    assert [t for t in await tasks_of(world, habit) if not t.archived] == []
    assert not (await _reload(world, habit)).is_sync_pending


async def test_a_habit_outside_the_periods_asked_for_stays_pending(
    world: World,
) -> None:
    """The gen did not look at it."""
    habit = await a_habit(world)
    await _rename(world, habit, "Read two books")

    await _gen(world, SyncTarget.HABITS, period=[RecurringTaskPeriod.MONTHLY])

    assert (await _reload(world, habit)).is_sync_pending


async def test_a_habit_skipping_this_week_gets_no_task(world: World) -> None:
    """By its skip rule."""
    habit = await a_habit(
        world, skip_rule=RecurringTaskSkipRule.do_custom_weekly_rel_yearly([1])
    )

    await _gen(world, SyncTarget.HABITS, gen_even_if_not_modified=True)

    assert await tasks_of(world, habit) == []


async def test_a_habit_repeating_less_loses_its_extra_tasks(world: World) -> None:
    """The ones past the new count."""
    habit = await a_habit(
        world,
        repeats_strategy=HabitRepeatsStrategy.ALL_SAME,
        repeats_in_period_count=3,
    )
    assert len(await tasks_of(world, habit)) == 3
    world.time.advance(minutes=1)
    async with world.uow() as uow:
        await uow.get_for(Habit).save(
            update_habit(
                habit,
                repeats_strategy=HabitRepeatsStrategy.ALL_SAME,
                repeats_in_period_count=2,
            )
        )

    entry = await _gen(world, SyncTarget.HABITS)

    assert len(entry.entity_removed_records) == 1
    assert sorted(
        t.recurring_repeat_index or 0
        for t in await tasks_of(world, habit)
        if not t.archived
    ) == [0, 1]


async def _reload_chore(world: World, chore: Chore) -> Chore:
    async with world.uow() as uow:
        return await uow.get_for(Chore).load_by_id(chore.ref_id)


async def _rename_chore(world: World, chore: Chore, name: str) -> Chore:
    """Change a chore as its update does: the chore alone, its tasks left behind."""
    world.time.advance(minutes=1)
    async with world.uow() as uow:
        return await uow.get_for(Chore).save(update_chore(chore, name=ChoreName(name)))


async def test_a_pending_chore_is_synced_and_its_task_takes_the_change(
    world: World,
) -> None:
    """Even a task changed after the chore was: the chore is what is pending."""
    chore = await a_chore(world)
    [task] = await chore_tasks_of(world, chore)
    pending = await _rename_chore(world, chore, "Feed the cat")
    assert pending.is_sync_pending
    world.time.advance(minutes=1)
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            dataclasses.replace(
                task, last_modified_time=world.domain_context().action_timestamp
            )
        )

    entry = await _gen(world, SyncTarget.CHORES)

    [redone] = await chore_tasks_of(world, chore)
    assert "Feed the cat" in str(redone.name)
    assert [r.ref_id for r in entry.entity_updated_records] == [task.ref_id]
    synced = await _reload_chore(world, chore)
    assert not synced.is_sync_pending
    assert synced.synced.name == ChoreName("Feed the cat")


async def test_a_chore_in_sync_leaves_its_task_alone(world: World) -> None:
    """Its task is already made from what it is."""
    chore = await a_chore(world)

    entry = await _gen(world, SyncTarget.CHORES)

    assert entry.entity_updated_records == []
    assert not (await _reload_chore(world, chore)).is_sync_pending


async def test_a_chore_changed_while_the_gen_ran_stays_pending(world: World) -> None:
    """Its tasks were made from what it was before, so it is not synced."""
    chore = await a_chore(world)
    loaded_by_the_gen = await _rename_chore(world, chore, "Feed the cat")
    await _rename_chore(world, loaded_by_the_gen, "Feed the dog")

    await GenService(
        world.ports.domain_storage_engine, concept_registry()
    )._mark_chore_synced(world.domain_context(), loaded_by_the_gen)

    after = await _reload_chore(world, chore)
    assert after.is_sync_pending
    assert after.synced.name == ChoreName("Water the plants")


async def test_a_suspended_chore_gets_no_task_but_is_synced(world: World) -> None:
    """There is nothing of it to catch up: when it is back, its tasks are new."""
    chore = await a_chore(world)
    [task] = await chore_tasks_of(world, chore)
    await _drop(world, task)
    world.time.advance(minutes=1)
    async with world.uow() as uow:
        await uow.get_for(Chore).save(
            update_chore(chore, name=ChoreName("Feed the cat"), suspended=True)
        )

    await _gen(world, SyncTarget.CHORES)

    assert [t for t in await chore_tasks_of(world, chore) if not t.archived] == []
    assert not (await _reload_chore(world, chore)).is_sync_pending


async def test_a_chore_outside_the_periods_asked_for_stays_pending(
    world: World,
) -> None:
    """The gen did not look at it."""
    chore = await a_chore(world)
    await _rename_chore(world, chore, "Feed the cat")

    await _gen(world, SyncTarget.CHORES, period=[RecurringTaskPeriod.MONTHLY])

    assert (await _reload_chore(world, chore)).is_sync_pending


async def _reload_metric(world: World, metric: Metric) -> Metric:
    async with world.uow() as uow:
        return await uow.get_for(Metric).load_by_id(metric.ref_id)


async def _metric_tasks(world: World, metric: Metric) -> list[InboxTask]:
    async with world.uow() as uow:
        return await uow.get_for(InboxTask).find_all_generic(
            allow_archived=True, owner=metric_link(metric)
        )


async def _change_metric(world: World, metric: Metric, **changes: Any) -> Metric:
    """Change a metric through its update: the metric alone, its tasks left behind."""
    world.time.advance(minutes=1)
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in MetricUpdateArgs.__dataclass_fields__
        if field != "ref_id"
    }
    result = await world.execute(
        MetricUpdateUseCase, MetricUpdateArgs(ref_id=metric.ref_id, **actions)
    )
    return result.updated_metric


async def test_a_pending_metric_has_all_its_tasks_made_again(world: World) -> None:
    """Every period's, from what it is now, and then it is synced."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    [task] = await _metric_tasks(world, metric)
    pending = await _change_metric(
        world, metric, name=MetricName("Body weight"), collection_eisen=Eisen.URGENT
    )
    assert pending.is_sync_pending
    assert await _metric_tasks(world, metric) == [task]

    entry = await _gen(world, SyncTarget.METRICS)

    [redone] = await _metric_tasks(world, metric)
    assert "Body weight" in str(redone.name)
    assert redone.eisen == Eisen.URGENT
    assert [r.ref_id for r in entry.entity_updated_records] == [task.ref_id]
    assert not (await _reload_metric(world, metric)).is_sync_pending


async def test_a_metric_that_stops_collecting_has_its_tasks_archived(
    world: World,
) -> None:
    """When it is synced, not when it changes."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    [yesterdays] = await _metric_tasks(world, metric)
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            yesterdays.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )
    world.time.advance(days=1)
    await _gen(world, SyncTarget.METRICS)
    await _change_metric(world, metric, collection_period=None)
    assert sorted(t.archived for t in await _metric_tasks(world, metric)) == [
        False,
        True,
    ]

    await _gen(world, SyncTarget.METRICS)
    await _gen(world, SyncTarget.METRICS, gen_even_if_not_modified=True)

    assert [t.archived for t in await _metric_tasks(world, metric)] == [True, True]
    assert not (await _reload_metric(world, metric)).is_sync_pending


async def test_a_metric_starting_to_collect_gets_its_task_when_synced(
    world: World,
) -> None:
    """Its update made none."""
    metric = await a_metric(world)
    await _change_metric(world, metric, collection_period=RecurringTaskPeriod.DAILY)
    assert await _metric_tasks(world, metric) == []

    await _gen(world, SyncTarget.METRICS)

    assert len(await _metric_tasks(world, metric)) == 1
    assert not (await _reload_metric(world, metric)).is_sync_pending


async def test_a_metric_outside_the_periods_asked_for_stays_pending(
    world: World,
) -> None:
    """The gen did not look at it."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    await _change_metric(world, metric, name=MetricName("Body weight"))

    await _gen(world, SyncTarget.METRICS, period=[RecurringTaskPeriod.MONTHLY])

    assert (await _reload_metric(world, metric)).is_sync_pending


async def test_a_metric_changed_while_the_gen_ran_stays_pending(
    world: World,
) -> None:
    """Its tasks were made from what it was before, so it is not synced."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    loaded_by_the_gen = await _change_metric(
        world, metric, name=MetricName("Body weight")
    )
    await _change_metric(world, loaded_by_the_gen, name=MetricName("Weight lost"))

    await GenService(
        world.ports.domain_storage_engine, concept_registry()
    )._mark_metric_synced(world.domain_context(), loaded_by_the_gen)

    assert (await _reload_metric(world, metric)).is_sync_pending


async def _change_person(world: World, person: Person, **changes: Any) -> Person:
    """Change a person through its update: the person alone, its tasks left behind."""
    world.time.advance(minutes=1)
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in PersonUpdateArgs.__dataclass_fields__
        if field != "ref_id"
    }
    result = await world.execute(
        PersonUpdateUseCase, PersonUpdateArgs(ref_id=person.ref_id, **actions)
    )
    return result.updated_person


async def _change_occasion(
    world: World, occasion: Occasion, **changes: Any
) -> Occasion:
    """Change an occasion through its update: its tasks and blocks left behind."""
    world.time.advance(minutes=1)
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in OccasionUpdateArgs.__dataclass_fields__
        if field != "ref_id"
    }
    result = await world.execute(
        OccasionUpdateUseCase, OccasionUpdateArgs(ref_id=occasion.ref_id, **actions)
    )
    return result.updated_occasion


async def _reload_person(world: World, person: Person) -> Person:
    reloaded = await load_person(world, person)
    assert reloaded is not None
    return reloaded


async def _reload_occasion(world: World, occasion: Occasion) -> Occasion:
    reloaded = await load_occasion(world, occasion)
    assert reloaded is not None
    return reloaded


async def test_a_pending_person_has_its_tasks_and_its_occasions_made_again(
    world: World,
) -> None:
    """Under its new name, and then it is synced."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    birthday = await an_occasion(world, grace)
    await regen(world, grace)
    await _change_person(world, grace, name=ContactName("Grace Murray"))

    await _gen(world, SyncTarget.PERSONS)

    [catch_up] = await person_tasks_of(world, person_link(grace))
    assert "Grace Murray" in str(catch_up.name)
    occasion_tasks = await person_tasks_of(world, occasion_link(birthday))
    assert occasion_tasks
    assert all("Grace Murray" in str(t.name) for t in occasion_tasks)
    assert not (await _reload_person(world, grace)).is_sync_pending


async def test_a_person_renamed_through_its_contact_catches_up_too(
    world: World,
) -> None:
    """It is not marked pending, but its tasks carry its contact's name."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    async with world.uow() as uow:
        link = await uow.get(ContactLinkRepository).load_optional_for_owner(
            person_link(grace)
        )
    assert link is not None
    world.time.advance(minutes=1)
    await world.execute(
        ContactUpdateUseCase,
        ContactUpdateArgs(
            ref_id=link.contacts_ref_ids[0],
            name=UpdateAction.change_to(ContactName("Grace Murray")),
        ),
    )

    await _gen(world, SyncTarget.PERSONS)

    [catch_up] = await person_tasks_of(world, person_link(grace))
    assert "Grace Murray" in str(catch_up.name)
    assert (await _reload_person(world, grace)).synced.name == ContactName(
        "Grace Murray"
    )


async def test_a_person_that_stops_catching_up_has_its_tasks_archived(
    world: World,
) -> None:
    """When it is synced, and it makes none after."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    await _change_person(world, grace, catch_up_period=None)

    await _gen(world, SyncTarget.PERSONS, period=[RecurringTaskPeriod.WEEKLY])

    [task] = await person_tasks_of(world, person_link(grace))
    assert task.archived
    assert not (await _reload_person(world, grace)).is_sync_pending


async def test_a_person_outside_the_periods_asked_for_stays_pending(
    world: World,
) -> None:
    """The gen did not look at it."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    await _change_person(world, grace, name=ContactName("Grace Murray"))

    await _gen(world, SyncTarget.PERSONS, period=[RecurringTaskPeriod.MONTHLY])

    assert (await _reload_person(world, grace)).is_sync_pending


async def test_a_person_changed_while_the_gen_ran_stays_pending(
    world: World,
) -> None:
    """Its tasks were made from what it was before, so it is not synced."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    loaded_by_the_gen = await _change_person(world, grace, catch_up_period=None)
    await _change_person(
        world, loaded_by_the_gen, catch_up_period=RecurringTaskPeriod.MONTHLY
    )

    await GenService(
        world.ports.domain_storage_engine, concept_registry()
    )._mark_person_synced(
        world.domain_context(), loaded_by_the_gen, ContactName("Grace Hopper")
    )

    assert (await _reload_person(world, grace)).is_sync_pending


async def test_a_pending_occasion_has_its_tasks_and_blocks_moved(
    world: World,
) -> None:
    """Each to its new day, and then it is synced."""
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await regen(world, grace)
    await _change_occasion(world, birthday, date=Birthday.build(1, 11))

    await _gen(world, SyncTarget.PERSONS)

    tasks = await person_tasks_of(world, occasion_link(birthday))
    assert {t.due_date.month for t in tasks if t.due_date} == {11}
    assert {b.start_date.month for b in await blocks_of(world, birthday)} == {11}
    assert not (await _reload_occasion(world, birthday)).is_sync_pending


async def test_an_occasion_changed_while_the_gen_ran_stays_pending(
    world: World,
) -> None:
    """Its tasks were made from what it was before, so it is not synced."""
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    loaded_by_the_gen = await _change_occasion(
        world, birthday, date=Birthday.build(1, 11)
    )
    await _change_occasion(world, loaded_by_the_gen, date=Birthday.build(2, 11))

    await GenService(
        world.ports.domain_storage_engine, concept_registry()
    )._mark_occasion_synced(world.domain_context(), loaded_by_the_gen)

    assert (await _reload_occasion(world, birthday)).is_sync_pending
