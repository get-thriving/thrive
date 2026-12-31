"""Tests for the stats of a journal."""

from jupiter.core.apps.journals.stats import JournalStats
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.report.period_result import ReportPeriodResult
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId


def test_new_stats_report_nothing_yet() -> None:
    """An empty report for the journal's day, period and sources."""
    stats = JournalStats.new_stats(
        make_domain_context(),
        journal_ref_id=EntityId("4"),
        today=ADate.from_str("2026-06-15"),
        period=RecurringTaskPeriod.WEEKLY,
        sources=["chores"],
    )

    assert stats.journal.ref_id == EntityId("4")
    assert stats.raw_key == EntityId("4")
    assert stats.report == ReportPeriodResult.empty(
        ADate.from_str("2026-06-15"), RecurringTaskPeriod.WEEKLY, ["chores"]
    )


def test_stats_can_be_made_from_a_report() -> None:
    """When it is worked out."""
    report = ReportPeriodResult.empty(
        ADate.from_str("2026-06-01"), RecurringTaskPeriod.MONTHLY, []
    )

    stats = JournalStats.new_stats_for_journal(
        make_domain_context(), journal_ref_id=EntityId("4"), report=report
    )

    assert stats.report == report
