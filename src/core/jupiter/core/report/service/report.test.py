"""Tests for computing a report of progress."""

import pytest
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, put_in_status
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.apps.chores.testing.builders import tasks_of as chore_tasks_of
from jupiter.core.apps.habits.sub.habit.use_case.archive import (
    HabitArchiveArgs,
    HabitArchiveUseCase,
)
from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.habits.testing.builders import tasks_of as habit_tasks_of
from jupiter.core.apps.journals.testing.builders import (
    generated_journals,
    writing_tasks_of,
)
from jupiter.core.apps.life_plan.testing.builders import a_goal, an_aspect
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.parent_link_namespace import (
    BIG_PLAN,
    CHORE,
    EMAIL_TASK,
    HABIT,
    JOURNAL,
    SLACK_TASK,
    TODO_TASK,
)
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan_task,
    a_todo_task,
    put_task_in_status,
)
from jupiter.core.features import UserFeature, WorkspaceFeature
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    an_email_task,
    inbox_tasks_of,
    with_push_integrations,
)
from jupiter.core.report.breakdown import ReportBreakdown
from jupiter.core.report.period_result import NestedResult, ReportPeriodResult
from jupiter.core.report.service.report import ReportService
from jupiter.core.testing.world import World
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def _report(
    world: World,
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    /,
    **kwargs: object,
) -> ReportPeriodResult:
    return await ReportService(world.ports.domain_storage_engine).do_it(
        await world.user(),
        await world.workspace(),
        world.time.get_current_date(),
        period,
        **kwargs,  # type: ignore[arg-type]
    )


def _per_source(result: NestedResult) -> dict[str, int]:
    return {p.source: p.count for p in result.per_source_cnt}


@pytest.mark.parametrize(
    ("feature", "filter_name"),
    [
        (WorkspaceFeature.HABITS, "filter_habit_ref_ids"),
        (WorkspaceFeature.CHORES, "filter_chore_ref_ids"),
        (WorkspaceFeature.METRICS, "filter_metric_ref_ids"),
        (WorkspaceFeature.PRM, "filter_person_ref_ids"),
        (WorkspaceFeature.LIFE_PLAN, "filter_aspect_ref_ids"),
    ],
)
async def test_a_filter_for_a_feature_that_is_off_is_refused(
    world: World, feature: WorkspaceFeature, filter_name: str
) -> None:
    """Even an empty one."""
    await world.set_workspace_feature(feature, False)

    no_ids: dict[str, object] = {filter_name: []}

    with pytest.raises(UnavailableForContextError):
        await _report(world, **no_ids)


async def test_a_source_of_a_feature_that_is_off_is_refused(world: World) -> None:
    """The todo tasks are always there."""
    await world.set_workspace_feature(WorkspaceFeature.HABITS, False)

    with pytest.raises(UnavailableForContextError):
        await _report(world, sources=[TODO_TASK, HABIT])
    report = await _report(world)
    assert HABIT not in report.sources
    assert TODO_TASK in report.sources


async def test_the_global_breakdown_is_the_default(world: World) -> None:
    """With no breakdown into periods."""
    report = await _report(world, breakdowns=[])

    assert report.breakdowns == [ReportBreakdown.GLOBAL]
    assert report.breakdown_period is None
    assert report.per_period_breakdown == []


@pytest.mark.parametrize(
    ("period", "breakdown_period"),
    [
        (RecurringTaskPeriod.YEARLY, RecurringTaskPeriod.QUARTERLY),
        (RecurringTaskPeriod.QUARTERLY, RecurringTaskPeriod.MONTHLY),
        (RecurringTaskPeriod.MONTHLY, RecurringTaskPeriod.WEEKLY),
        (RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.DAILY),
    ],
)
async def test_periods_are_broken_down_one_size_smaller_by_default(
    world: World, period: RecurringTaskPeriod, breakdown_period: RecurringTaskPeriod
) -> None:
    """When none is asked for."""
    report = await _report(world, period, breakdowns=[ReportBreakdown.PERIODS])

    assert report.breakdown_period == breakdown_period


async def test_a_day_cannot_be_broken_down(world: World) -> None:
    """There is nothing smaller."""
    with pytest.raises(InputValidationError):
        await _report(
            world, RecurringTaskPeriod.DAILY, breakdowns=[ReportBreakdown.PERIODS]
        )


@pytest.mark.parametrize(
    "breakdown_period", [RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.MONTHLY]
)
async def test_the_breakdown_must_be_smaller_than_the_period(
    world: World, breakdown_period: RecurringTaskPeriod
) -> None:
    """A week cannot be broken into weeks or months."""
    with pytest.raises(InputValidationError):
        await _report(world, breakdown_period=breakdown_period)


async def test_inbox_tasks_are_counted_by_status_and_source(world: World) -> None:
    """Made this week, and moved on this week."""
    await put_task_in_status(world, await a_todo_task(world), InboxTaskStatus.DONE)
    await put_task_in_status(world, await a_todo_task(world), InboxTaskStatus.NOT_DONE)
    await put_task_in_status(
        world, await a_todo_task(world), InboxTaskStatus.IN_PROGRESS
    )
    await a_todo_task(world)
    big_plan = await a_big_plan(world)
    await put_task_in_status(
        world, await a_big_plan_task(world, big_plan), InboxTaskStatus.DONE
    )

    summary = (await _report(world)).global_inbox_tasks_summary

    assert summary.created.total_cnt == 5
    assert _per_source(summary.created) == {TODO_TASK: 4, BIG_PLAN: 1}
    assert _per_source(summary.done) == {TODO_TASK: 1, BIG_PLAN: 1}
    assert _per_source(summary.not_done) == {TODO_TASK: 1}
    assert _per_source(summary.working) == {TODO_TASK: 1}
    assert _per_source(summary.not_started) == {TODO_TASK: 1}


async def test_tasks_not_touched_in_the_period_are_left_out(world: World) -> None:
    """Last week's work is not this week's."""
    await a_todo_task(world)
    world.time.advance(days=8)

    report = await _report(world)

    assert report.global_inbox_tasks_summary.created.total_cnt == 0
    assert report.global_inbox_tasks_summary.not_started.total_cnt == 0


async def test_big_plans_are_counted_with_those_finished_named(world: World) -> None:
    """Done and not done apart."""
    done = await put_in_status(
        world, await a_big_plan(world, "Move"), BigPlanStatus.DONE
    )
    failed = await put_in_status(
        world, await a_big_plan(world, "Swim"), BigPlanStatus.NOT_DONE
    )
    await put_in_status(
        world, await a_big_plan(world, "Paint"), BigPlanStatus.IN_PROGRESS
    )
    await a_big_plan(world, "Cook")

    summary = (await _report(world)).global_big_plans_summary

    assert (
        summary.created_cnt,
        summary.done_cnt,
        summary.not_done_cnt,
        summary.working_cnt,
        summary.not_started_cnt,
    ) == (4, 1, 1, 1, 1)
    assert [b.ref_id for b in summary.done_big_plans] == [done.ref_id]
    assert [b.ref_id for b in summary.not_done_big_plans] == [failed.ref_id]


async def test_big_plans_are_broken_down_by_aspect_and_goal(world: World) -> None:
    """Goals that are archived are left out."""
    health = await an_aspect(world, "Health")
    wealth = await an_aspect(world, "Wealth")
    marathon = await a_goal(world, health, "Run a marathon")
    await a_big_plan(
        world, "Train", aspect_ref_id=health.ref_id, goal_ref_id=marathon.ref_id
    )
    await a_big_plan(world, "Save", aspect_ref_id=wealth.ref_id)
    await a_big_plan(world, "Invest", aspect_ref_id=wealth.ref_id)

    report = await _report(world)

    by_aspect = {
        a.ref_id: a.big_plans_summary.created_cnt for a in report.per_aspect_breakdown
    }
    assert by_aspect == {health.ref_id: 1, wealth.ref_id: 2}
    assert [
        (g.ref_id, g.big_plans_summary.created_cnt) for g in report.per_goal_breakdown
    ] == [(marathon.ref_id, 1)]


async def test_only_what_hangs_off_the_aspects_asked_for_is_reported(
    world: World,
) -> None:
    """And nothing at all for an aspect filter that matches none."""
    health = await an_aspect(world, "Health")
    wealth = await an_aspect(world, "Wealth")
    await a_big_plan(world, "Train", aspect_ref_id=health.ref_id)
    await a_big_plan(world, "Save", aspect_ref_id=wealth.ref_id)
    await a_habit(world, "Stretch", aspect_ref_id=health.ref_id)
    await a_habit(world, "Budget", aspect_ref_id=wealth.ref_id)

    report = await _report(world, filter_aspect_ref_ids=[health.ref_id])

    assert [b.ref_id for b in report.per_aspect_breakdown] == [health.ref_id]
    assert report.global_big_plans_summary.created_cnt == 1
    assert [h.name.the_name for h in report.per_habit_breakdown] == ["Stretch"]

    nothing = await _report(world, filter_aspect_ref_ids=[EntityId("999")])

    assert nothing.global_big_plans_summary.created_cnt == 0
    assert nothing.per_habit_breakdown == []
    assert nothing.per_aspect_breakdown == []


async def test_habits_and_chores_are_broken_down_by_their_tasks(world: World) -> None:
    """Archived habits are left out."""
    habit = await a_habit(world, "Read")
    gone = await a_habit(world, "Smoke less")
    chore = await a_chore(world)
    [habit_task] = await habit_tasks_of(world, habit)
    await put_task_in_status(world, habit_task, InboxTaskStatus.DONE)
    [chore_task] = await chore_tasks_of(world, chore)
    await put_task_in_status(world, chore_task, InboxTaskStatus.NOT_DONE)
    await world.execute(HabitArchiveUseCase, HabitArchiveArgs(ref_id=gone.ref_id))

    report = await _report(world)

    [per_habit] = report.per_habit_breakdown
    assert per_habit.ref_id == habit.ref_id
    assert per_habit.period == RecurringTaskPeriod.WEEKLY
    assert (per_habit.summary.done_cnt, per_habit.summary.done_ratio) == (1, 1.0)
    [per_chore] = report.per_chore_breakdown
    assert per_chore.ref_id == chore.ref_id
    assert (per_chore.summary.not_done_cnt, per_chore.summary.not_done_ratio) == (
        1,
        1.0,
    )
    assert _per_source(report.global_inbox_tasks_summary.created).keys() >= {
        HABIT,
        CHORE,
    }


async def test_big_plans_are_broken_down_by_their_tasks(world: World) -> None:
    """With the share of them done."""
    big_plan = await a_big_plan(world)
    await put_task_in_status(
        world, await a_big_plan_task(world, big_plan), InboxTaskStatus.DONE
    )
    await a_big_plan_task(world, big_plan)
    await a_big_plan(world, "Idle")

    [per_big_plan] = (await _report(world)).per_big_plan_breakdown

    assert per_big_plan.ref_id == big_plan.ref_id
    assert per_big_plan.summary.created_cnt == 2
    assert per_big_plan.summary.done_ratio == 0.5


async def test_a_period_is_broken_down_up_to_today(world: World) -> None:
    """One item a day of the week so far."""
    await a_todo_task(world)
    world.time.advance(days=2)
    await a_todo_task(world)

    report = await _report(world, breakdowns=[ReportBreakdown.PERIODS])

    assert len(report.per_period_breakdown) == 3
    created = [
        p.inbox_tasks_summary.created.total_cnt for p in report.per_period_breakdown
    ]
    assert created == [1, 0, 1]


async def test_the_scores_come_with_gamification_on(world: World) -> None:
    """And not without it."""
    assert (await _report(world)).user_score_overview is None

    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )

    overview = (await _report(world)).user_score_overview
    assert overview is not None
    assert overview.lifetime_score.total_score == 0


async def test_email_and_slack_filters_are_refused_while_they_are_off(
    world: World,
) -> None:
    """Which they are, out of the box."""
    with pytest.raises(UnavailableForContextError, match="email-tasks"):
        await _report(world, filter_email_task_ref_ids=[])
    with pytest.raises(UnavailableForContextError, match="slack-tasks"):
        await _report(world, filter_slack_task_ref_ids=[])
    report = await _report(world)
    assert EMAIL_TASK not in report.sources
    assert SLACK_TASK not in report.sources


async def test_the_writing_tasks_of_journals_are_counted(world: World) -> None:
    """They are the workspace's own, with no owner to filter on."""
    tasks = [
        task
        for journal in await generated_journals(world)
        for task in await writing_tasks_of(world, journal)
    ]

    summary = (await _report(world)).global_inbox_tasks_summary

    assert tasks != []
    assert _per_source(summary.created)[JOURNAL] == len(tasks)


async def test_the_tasks_of_email_and_slack_tasks_are_counted(world: World) -> None:
    """Under their own sources, and only those asked for when filtered."""
    await with_push_integrations(world)
    email = await an_email_task(world)
    await an_email_task(world, "Another")
    slack = await a_slack_task(world)
    [email_task] = await inbox_tasks_of(world, email)
    await put_task_in_status(world, email_task, InboxTaskStatus.DONE)

    summary = (await _report(world)).global_inbox_tasks_summary
    assert _per_source(summary.created) == {EMAIL_TASK: 2, SLACK_TASK: 1}
    assert _per_source(summary.done) == {EMAIL_TASK: 1}
    assert _per_source(summary.not_started) == {EMAIL_TASK: 1, SLACK_TASK: 1}

    filtered = (
        await _report(
            world,
            filter_email_task_ref_ids=[email.ref_id],
            filter_slack_task_ref_ids=[slack.ref_id],
        )
    ).global_inbox_tasks_summary
    assert _per_source(filtered.created) == {EMAIL_TASK: 1, SLACK_TASK: 1}


async def test_a_breakdown_period_asked_for_is_the_one_used(world: World) -> None:
    """Any smaller than the period will do."""
    report = await _report(
        world,
        RecurringTaskPeriod.MONTHLY,
        breakdowns=[ReportBreakdown.PERIODS],
        breakdown_period=RecurringTaskPeriod.WEEKLY,
    )

    assert report.breakdown_period == RecurringTaskPeriod.WEEKLY


@pytest.mark.parametrize(
    "features_off",
    [
        [WorkspaceFeature.BIG_PLANS],
        [
            WorkspaceFeature.BIG_PLANS,
            WorkspaceFeature.LIFE_PLAN,
            WorkspaceFeature.CHORES,
            WorkspaceFeature.METRICS,
            WorkspaceFeature.PRM,
        ],
    ],
)
async def test_what_is_of_a_feature_that_is_off_is_left_out(
    world: World, features_off: list[WorkspaceFeature]
) -> None:
    """Its breakdowns are empty."""
    await a_big_plan(world)
    for feature in features_off:
        await world.set_workspace_feature(feature, False)

    report = await _report(world, breakdowns=list(ReportBreakdown))

    assert report.per_big_plan_breakdown == []
    assert report.global_big_plans_summary.created_cnt == 0
    assert all(
        aspect.big_plans_summary.created_cnt == 0
        for aspect in report.per_aspect_breakdown
    )
    if WorkspaceFeature.LIFE_PLAN in features_off:
        assert report.per_aspect_breakdown == []
        assert report.per_goal_breakdown == []
        assert report.per_chore_breakdown == []


async def test_tasks_at_work_or_given_up_are_counted_apart(world: World) -> None:
    """For a big plan, and for a habit."""
    big_plan = await a_big_plan(world)
    await put_task_in_status(
        world, await a_big_plan_task(world, big_plan), InboxTaskStatus.IN_PROGRESS
    )
    await put_task_in_status(
        world, await a_big_plan_task(world, big_plan), InboxTaskStatus.NOT_DONE
    )
    habit = await a_habit(world, "Read")
    [habit_task] = await habit_tasks_of(world, habit)
    await put_task_in_status(world, habit_task, InboxTaskStatus.IN_PROGRESS)

    report = await _report(world)

    [per_big_plan] = report.per_big_plan_breakdown
    assert (per_big_plan.summary.working_cnt, per_big_plan.summary.not_done_cnt) == (
        1,
        1,
    )
    [per_habit] = report.per_habit_breakdown
    assert per_habit.summary.working_cnt == 1


async def test_what_was_made_before_the_period_is_not_counted_as_made(
    world: World,
) -> None:
    """Only as finished in it."""
    big_plan = await a_big_plan(world)
    big_plan_task = await a_big_plan_task(world, big_plan)
    habit = await a_habit(world, "Read")
    [habit_task] = await habit_tasks_of(world, habit)
    world.time.advance(days=7)
    await put_task_in_status(world, big_plan_task, InboxTaskStatus.DONE)
    await put_task_in_status(world, habit_task, InboxTaskStatus.DONE)
    await put_in_status(world, big_plan, BigPlanStatus.DONE)

    report = await _report(world)

    [per_big_plan] = report.per_big_plan_breakdown
    assert (per_big_plan.summary.created_cnt, per_big_plan.summary.done_cnt) == (0, 1)
    [per_habit] = report.per_habit_breakdown
    assert (per_habit.summary.created_cnt, per_habit.summary.done_cnt) == (0, 1)
    assert report.global_big_plans_summary.created_cnt == 0
    assert report.global_big_plans_summary.done_cnt == 1
