"""Tests for a time plan, a plan for a period of time."""

import pytest
from jupiter.core.apps.time_plans.root import (
    CannotModifyGeneratedTimePlanError,
    TimePlan,
)
from jupiter.core.apps.time_plans.source import TimePlanSource
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_WEEKLY = RecurringTaskPeriod.WEEKLY


def _by_hand(
    right_now: str = "2026-06-17", period: RecurringTaskPeriod = _WEEKLY
) -> TimePlan:
    return TimePlan.new_time_plan_for_user(
        make_domain_context(),
        time_plan_domain_ref_id=EntityId("1"),
        right_now=ADate.from_str(right_now),
        period=period,
    )


def _generated() -> TimePlan:
    return TimePlan.new_time_plan_generated(
        make_domain_context(),
        time_plan_domain_ref_id=EntityId("1"),
        right_now=ADate.from_str("2026-06-12"),
        period=_WEEKLY,
        timeline="2026,Q2,Jun,W25",
        start_date=ADate.from_str("2026-06-15"),
        end_date=ADate.from_str("2026-06-21"),
    )


def test_a_plan_made_by_hand_covers_the_period_of_its_day() -> None:
    """From its first day to its last, named after the day."""
    time_plan = _by_hand()

    assert time_plan.source == TimePlanSource.USER
    assert time_plan.time_plan_domain.ref_id == EntityId("1")
    assert str(time_plan.name) == "Weekly plan for 2026-06-17"
    assert str(time_plan.start_date) == "2026-06-15"
    assert str(time_plan.end_date) == "2026-06-21"
    assert time_plan.timeline == _generated().timeline


@pytest.mark.parametrize(
    ("period", "start", "end"),
    [
        (RecurringTaskPeriod.DAILY, "2026-06-17", "2026-06-17"),
        (RecurringTaskPeriod.MONTHLY, "2026-06-01", "2026-06-30"),
        (RecurringTaskPeriod.QUARTERLY, "2026-04-01", "2026-06-30"),
        (RecurringTaskPeriod.YEARLY, "2026-01-01", "2026-12-31"),
    ],
)
def test_each_period_covers_its_own_days(
    period: RecurringTaskPeriod, start: str, end: str
) -> None:
    """A day, a month, a quarter or a year."""
    time_plan = _by_hand(period=period)

    assert (str(time_plan.start_date), str(time_plan.end_date)) == (start, end)
    assert str(time_plan.name).startswith(period.value.capitalize())


def test_a_generated_plan_takes_its_dates_as_given() -> None:
    """From the schedule of what generates it."""
    time_plan = _generated()

    assert time_plan.source == TimePlanSource.GENERATED
    assert str(time_plan.name) == "Weekly plan for 2026-06-12"
    assert str(time_plan.right_now) == "2026-06-12"
    assert str(time_plan.start_date) == "2026-06-15"


def test_a_plan_made_by_hand_moves_in_time() -> None:
    """To another day or period, its dates and name following."""
    time_plan = _by_hand()

    moved = time_plan.change_time_config(
        make_domain_context(),
        right_now=UpdateAction.change_to(ADate.from_str("2026-07-02")),
        period=UpdateAction.do_nothing(),
    )
    widened = time_plan.change_time_config(
        make_domain_context(),
        right_now=UpdateAction.do_nothing(),
        period=UpdateAction.change_to(RecurringTaskPeriod.MONTHLY),
    )

    assert str(moved.name) == "Weekly plan for 2026-07-02"
    assert (str(moved.start_date), str(moved.end_date)) == ("2026-06-29", "2026-07-05")
    assert moved.timeline != time_plan.timeline
    assert widened.period == RecurringTaskPeriod.MONTHLY
    assert str(widened.name) == "Monthly plan for 2026-06-17"
    assert (str(widened.start_date), str(widened.end_date)) == (
        "2026-06-01",
        "2026-06-30",
    )


def test_a_generated_plan_does_not_move_in_time() -> None:
    """It follows its settings instead."""
    with pytest.raises(CannotModifyGeneratedTimePlanError):
        _generated().change_time_config(
            make_domain_context(),
            right_now=UpdateAction.change_to(ADate.from_str("2026-07-02")),
            period=UpdateAction.do_nothing(),
        )


def test_a_generated_plan_follows_its_settings_for_a_new_day() -> None:
    """Made for another day of the same period, its name says so."""
    time_plan = _generated()

    followed = time_plan.update_link_to_time_plan_domain(
        make_domain_context(), right_now=ADate.from_str("2026-06-14")
    )

    assert str(followed.right_now) == "2026-06-14"
    assert str(followed.name) == "Weekly plan for 2026-06-14"
    assert followed.timeline == time_plan.timeline
    assert followed.start_date == time_plan.start_date
    assert followed.end_date == time_plan.end_date


def test_a_plan_made_by_hand_does_not_follow_the_settings() -> None:
    """It is not theirs to change."""
    with pytest.raises(InputValidationError, match="Only a generated time plan"):
        _by_hand().update_link_to_time_plan_domain(
            make_domain_context(), right_now=ADate.from_str("2026-06-14")
        )


@pytest.mark.parametrize(
    ("period", "inbox_tasks"),
    [
        (RecurringTaskPeriod.DAILY, True),
        (RecurringTaskPeriod.WEEKLY, True),
        (RecurringTaskPeriod.MONTHLY, False),
        (RecurringTaskPeriod.QUARTERLY, False),
        (RecurringTaskPeriod.YEARLY, False),
    ],
)
def test_only_short_plans_take_inbox_tasks(
    period: RecurringTaskPeriod, inbox_tasks: bool
) -> None:
    """Every plan takes big plans."""
    time_plan = _by_hand(period=period)

    assert time_plan.allows_inbox_tasks is inbox_tasks
    assert time_plan.allows_big_plans


def test_the_name_says_the_period_and_the_day() -> None:
    """Whoever made the plan."""
    name = TimePlan.build_name(
        ADate.from_str("2026-01-05"), RecurringTaskPeriod.QUARTERLY
    )

    assert str(name) == "Quarterly plan for 2026-01-05"
