"""Tests for reporting on progress."""

from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_todo_task
from jupiter.core.report.use_case.report import ReportArgs, ReportUseCase
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate


def _args(today: ADate | None = None) -> ReportArgs:
    return ReportArgs(
        today=today,
        period=RecurringTaskPeriod.WEEKLY,
        sources=None,
        breakdowns=None,
        filter_aspect_ref_ids=None,
        filter_big_plan_ref_ids=None,
        filter_habit_ref_ids=None,
        filter_chore_ref_ids=None,
        filter_metric_ref_ids=None,
        filter_person_ref_ids=None,
        filter_slack_task_ref_ids=None,
        filter_email_task_ref_ids=None,
        breakdown_period=None,
    )


async def test_reports_on_today_by_default(world: World) -> None:
    """The week the user is in."""
    await a_todo_task(world)

    result = await world.execute(ReportUseCase, _args())

    assert result.period_result.today == world.time.get_current_date()
    assert result.period_result.global_inbox_tasks_summary.created.total_cnt == 1


async def test_reports_on_the_day_asked_for(world: World) -> None:
    """A week from another time."""
    await a_todo_task(world)

    result = await world.execute(ReportUseCase, _args(ADate.from_str("2026-05-01")))

    assert result.period_result.today == ADate.from_str("2026-05-01")
    assert result.period_result.global_inbox_tasks_summary.created.total_cnt == 0
