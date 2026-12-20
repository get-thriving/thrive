"""Tests for a journal."""

import pytest
from jupiter.core.apps.journals.root import CannotModifyGeneratedJournalError, Journal
from jupiter.core.apps.journals.source import JournalSource
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.errors import InputValidationError
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction

_LATER = make_domain_context(at=DEFAULT_TEST_TIME.add_minutes(5))


def _written(day: str = "2026-06-17") -> Journal:
    return Journal.new_journal_for_user(
        make_domain_context(),
        journal_collection_ref_id=EntityId("1"),
        right_now=ADate.from_str(day),
        period=RecurringTaskPeriod.WEEKLY,
    )


def _generated() -> Journal:
    return Journal.new_journal_generated(
        make_domain_context(),
        journal_collection_ref_id=EntityId("1"),
        right_now=ADate.from_str("2026-06-18"),
        period=RecurringTaskPeriod.WEEKLY,
        timeline="2026,Q2,Jun,W25",
    )


def test_a_journal_is_named_for_its_period_and_day() -> None:
    """And falls in the timeline of that period."""
    journal = _written()

    assert journal.name == EntityName("Weekly journal for 2026-06-17")
    assert journal.source == JournalSource.USER
    assert journal.timeline == "2026,Q2,Jun,W25"
    assert Journal.build_name(
        ADate.from_str("2026-06-01"), RecurringTaskPeriod.MONTHLY
    ) == EntityName("Monthly journal for 2026-06-01")


def test_a_generated_journal_keeps_the_timeline_it_is_given() -> None:
    """As the generation works it out."""
    journal = _generated()

    assert journal.source == JournalSource.GENERATED
    assert journal.timeline == "2026,Q2,Jun,W25"


def test_a_written_journal_moves_in_time() -> None:
    """Its day, period, name and timeline together."""
    journal = _written()

    moved = journal.change_time_config(
        _LATER,
        right_now=UpdateAction.change_to(ADate.from_str("2026-07-01")),
        period=UpdateAction.change_to(RecurringTaskPeriod.MONTHLY),
    )
    kept = journal.change_time_config(
        _LATER, right_now=UpdateAction.do_nothing(), period=UpdateAction.do_nothing()
    )

    assert moved.name == EntityName("Monthly journal for 2026-07-01")
    assert (moved.right_now, moved.period) == (
        ADate.from_str("2026-07-01"),
        RecurringTaskPeriod.MONTHLY,
    )
    assert moved.timeline == "2026,Q3,Jul"
    assert (kept.right_now, kept.period, kept.timeline) == (
        journal.right_now,
        journal.period,
        journal.timeline,
    )


def test_a_generated_journal_keeps_its_time() -> None:
    """It follows the journal settings, so changing it is refused, as a bad input."""
    with pytest.raises(CannotModifyGeneratedJournalError) as error:
        _generated().change_time_config(
            _LATER,
            right_now=UpdateAction.change_to(ADate.from_str("2026-07-01")),
            period=UpdateAction.do_nothing(),
        )

    assert isinstance(error.value, InputValidationError)


def test_only_a_generated_journal_follows_its_collection() -> None:
    """To a new day; a written one is refused."""
    followed = _generated().update_link_to_journal_collection(
        _LATER, right_now=ADate.from_str("2026-06-19")
    )

    assert followed.right_now == ADate.from_str("2026-06-19")
    with pytest.raises(CannotModifyGeneratedJournalError):
        _written().update_link_to_journal_collection(
            _LATER, right_now=ADate.from_str("2026-06-19")
        )
