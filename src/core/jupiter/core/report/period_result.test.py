"""Tests for the result of a report."""

from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.parent_link_namespace import (
    ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES,
    TODO_TASK,
)
from jupiter.core.gamification.user_score_overview import UserScoreOverview
from jupiter.core.report.breakdown import ReportBreakdown
from jupiter.core.report.period_result import (
    RecurringTaskWorkSummary,
    ReportPeriodResult,
)
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.base.adate import ADate

_TODAY = ADate.from_str("2026-06-15")


def test_an_empty_report_has_nothing_in_it() -> None:
    """But a zero for every source, and the global and big plan breakdowns."""
    report = ReportPeriodResult.empty(_TODAY, RecurringTaskPeriod.WEEKLY, [TODO_TASK])

    assert report.today == _TODAY
    assert report.period == RecurringTaskPeriod.WEEKLY
    assert report.sources == [TODO_TASK]
    assert report.breakdowns == [ReportBreakdown.GLOBAL, ReportBreakdown.BIG_PLANS]
    summary = report.global_inbox_tasks_summary
    for result in (
        summary.created,
        summary.not_started,
        summary.working,
        summary.not_done,
        summary.done,
    ):
        assert result.total_cnt == 0
        assert [p.source for p in result.per_source_cnt] == list(
            ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES
        )
        assert all(p.count == 0 for p in result.per_source_cnt)
    assert report.global_big_plans_summary.done_big_plans == []
    assert report.per_big_plan_breakdown == []
    assert report.user_score_overview == UserScoreOverview.empty()


def test_is_stored_and_read_back() -> None:
    """Whole."""
    report = ReportPeriodResult.empty(_TODAY, RecurringTaskPeriod.MONTHLY, [TODO_TASK])

    assert stored_and_read_back(report) == report


def test_the_streak_plot_is_no_longer_compared() -> None:
    """It is kept only so the API does not break."""
    summary = RecurringTaskWorkSummary(1, 0, 0, 0, 0.0, 1, 1.0, streak_plot="xx")

    assert summary == RecurringTaskWorkSummary(1, 0, 0, 0, 0.0, 1, 1.0)
