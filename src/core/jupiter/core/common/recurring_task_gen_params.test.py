"""Tests for recurring task gen params."""

import dataclasses
from typing import Any

import pytest
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_due_at_day import RecurringTaskDueAtDay
from jupiter.core.common.recurring_task_due_at_month import RecurringTaskDueAtMonth
from jupiter.core.common.recurring_task_gen_params import (
    RecurringTaskGenParams,
    build_gen_params_update,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.recurring_task_skip_rule import RecurringTaskSkipRule
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

NAME = EntityName("A task")
# Week 51 of 2023, an odd week: Monday 2023-12-18 through Sunday 2023-12-24.
WEEK_START = ADate.from_str("2023-12-18")
WEEK_END = ADate.from_str("2023-12-24")
# An even week: Monday 2023-12-11 through Sunday 2023-12-17.
EVEN_WEEK_START = ADate.from_str("2023-12-11")
EVEN_WEEK_END = ADate.from_str("2023-12-17")
TUESDAY = ADate.from_str("2023-12-19")


def _params(
    period: RecurringTaskPeriod,
    skip_rule: RecurringTaskSkipRule | None = None,
) -> RecurringTaskGenParams:
    return RecurringTaskGenParams(
        period=period,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_from_day=None,
        actionable_from_month=None,
        due_at_day=None,
        due_at_month=None,
        skip_rule=skip_rule,
    )


def test_weekly_even_skip_hides_odd_week() -> None:
    params = _params(RecurringTaskPeriod.WEEKLY, RecurringTaskSkipRule.do_even())

    assert params.would_generate_in_time_plan(WEEK_START, WEEK_END, NAME) is False
    assert (
        params.would_generate_in_time_plan(EVEN_WEEK_START, EVEN_WEEK_END, NAME) is True
    )


def test_weekly_even_skip_keeps_only_one_of_adjacent_2026_weeks() -> None:
    params = _params(RecurringTaskPeriod.WEEKLY, RecurringTaskSkipRule.do_even())
    # Week 35 (odd): Mon 2026-08-24 through Sun 2026-08-30.
    odd_week_start = ADate.from_str("2026-08-24")
    odd_week_end = ADate.from_str("2026-08-30")
    # Week 36 (even): Mon 2026-08-31 through Sun 2026-09-06, containing 1 Sep.
    even_week_start = ADate.from_str("2026-08-31")
    even_week_end = ADate.from_str("2026-09-06")
    first_of_sep = ADate.from_str("2026-09-01")

    assert (
        params.would_generate_in_time_plan(odd_week_start, odd_week_end, NAME) is False
    )
    assert (
        params.would_generate_in_time_plan(even_week_start, even_week_end, NAME) is True
    )
    assert (
        params.would_generate_in_time_plan(odd_week_start, odd_week_start, NAME)
        is False
    )
    assert params.would_generate_in_time_plan(first_of_sep, first_of_sep, NAME) is True


def test_weekly_odd_skip_keeps_odd_week() -> None:
    params = _params(RecurringTaskPeriod.WEEKLY, RecurringTaskSkipRule.do_odd())

    assert params.would_generate_in_time_plan(WEEK_START, WEEK_END, NAME) is True
    assert (
        params.would_generate_in_time_plan(EVEN_WEEK_START, EVEN_WEEK_END, NAME)
        is False
    )


def test_weekly_without_skip_always_generates() -> None:
    params = _params(RecurringTaskPeriod.WEEKLY)

    assert params.would_generate_in_time_plan(WEEK_START, WEEK_END, NAME) is True
    assert (
        params.would_generate_in_time_plan(EVEN_WEEK_START, EVEN_WEEK_END, NAME) is True
    )


def test_daily_even_skip_generates_some_days_in_week() -> None:
    params = _params(RecurringTaskPeriod.DAILY, RecurringTaskSkipRule.do_even())

    assert params.would_generate_in_time_plan(WEEK_START, WEEK_END, NAME) is True


def test_daily_custom_weekday_only_on_that_day() -> None:
    sunday_only = RecurringTaskSkipRule.do_custom_daily_rel_weekly([7])
    params = _params(RecurringTaskPeriod.DAILY, sunday_only)

    assert params.would_generate_in_time_plan(WEEK_START, WEEK_END, NAME) is True
    assert params.would_generate_in_time_plan(TUESDAY, TUESDAY, NAME) is False


def test_monthly_generates_inside_its_month() -> None:
    params = _params(RecurringTaskPeriod.MONTHLY)

    assert params.would_generate_in_time_plan(WEEK_START, WEEK_END, NAME) is True


def test_schedule_keep_predicate_can_block_generation() -> None:
    params = _params(RecurringTaskPeriod.WEEKLY)

    assert (
        params.would_generate_in_time_plan(
            WEEK_START, WEEK_END, NAME, schedule_keep_predicate=lambda _: False
        )
        is False
    )


@pytest.mark.parametrize(
    ("period", "fields", "error"),
    [
        (
            RecurringTaskPeriod.WEEKLY,
            {"actionable_from_day": 5, "due_at_day": 3},
            "Actionable day",
        ),
        (
            RecurringTaskPeriod.YEARLY,
            {"actionable_from_month": 6, "due_at_month": 3},
            "Actionable month",
        ),
        (
            RecurringTaskPeriod.YEARLY,
            {
                "actionable_from_month": 3,
                "due_at_month": 3,
                "actionable_from_day": 20,
                "due_at_day": 10,
            },
            "Actionable day",
        ),
    ],
)
def test_a_task_cannot_be_actionable_after_it_is_due(
    period: RecurringTaskPeriod, fields: dict[str, int], error: str
) -> None:
    """By day, by month, or by day within the same month."""
    days: dict[str, Any] = {
        name: RecurringTaskDueAtDay(value)
        for name, value in fields.items()
        if name.endswith("_day")
    }
    months: dict[str, Any] = {
        name: RecurringTaskDueAtMonth(value)
        for name, value in fields.items()
        if name.endswith("_month")
    }
    with pytest.raises(InputValidationError, match=error):
        dataclasses.replace(_params(period), **days, **months)


def test_a_skip_rule_must_suit_the_period() -> None:
    """Days of a week mean nothing to a monthly task."""
    with pytest.raises(InputValidationError, match="is not compatible"):
        _params(
            RecurringTaskPeriod.MONTHLY,
            RecurringTaskSkipRule.do_custom_daily_rel_weekly([1]),
        )


def _update(
    current: RecurringTaskGenParams | None, **changes: object
) -> UpdateAction[RecurringTaskGenParams | None]:
    fields = (
        "period",
        "eisen",
        "difficulty",
        "actionable_from_day",
        "actionable_from_month",
        "due_at_day",
        "due_at_month",
    )
    actions: dict[str, Any] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in fields
    }
    return build_gen_params_update(current, **actions)


def test_an_update_that_changes_nothing_does_nothing() -> None:
    """Whether or not there are params."""
    assert not _update(_params(RecurringTaskPeriod.DAILY)).should_change
    assert not _update(None).should_change


def test_an_update_keeps_what_it_does_not_change() -> None:
    """And takes what it does."""
    current = dataclasses.replace(
        _params(RecurringTaskPeriod.MONTHLY),
        eisen=Eisen.IMPORTANT,
        due_at_day=RecurringTaskDueAtDay.build(RecurringTaskPeriod.MONTHLY, 10),
    )

    updated = _update(current, difficulty=Difficulty.HARD).just_the_value

    assert updated == dataclasses.replace(current, difficulty=Difficulty.HARD)


def test_an_update_without_a_period_drops_the_params() -> None:
    """There is nothing to generate."""
    current = _params(RecurringTaskPeriod.DAILY)

    assert _update(current, period=None).just_the_value is None
    assert _update(None, eisen=Eisen.IMPORTANT).just_the_value is None


def test_new_params_take_the_defaults_for_what_is_not_said() -> None:
    """A regular, easy task with no days set."""
    updated = _update(None, period=RecurringTaskPeriod.WEEKLY).just_the_value

    assert updated == _params(RecurringTaskPeriod.WEEKLY)
