"""Tests for the habit entity."""

import dataclasses
from typing import Any

import pytest
from jupiter.core.apps.habits.repeats_strategy import HabitRepeatsStrategy
from jupiter.core.apps.habits.sub.habit.name import HabitName
from jupiter.core.apps.habits.testing.builders import (
    habit_gen_params,
    new_habit,
    update_habit,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import build_scheduling_params
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction

# The tests' time is Monday 2026-06-15.
TODAY = ADate.from_components(2026, 6, 15)


def test_a_new_habit_is_live_and_not_suspended() -> None:
    """With what it was given, and no repeats."""
    habit = new_habit()

    assert habit.name == HabitName("Read a book")
    assert not habit.suspended
    assert not habit.archived
    assert habit.repeats_strategy is None
    assert habit.repeats_in_period_count is None


def test_a_weekly_habit_can_repeat_in_its_week() -> None:
    """Twice or more, with a way of spreading the repeats."""
    habit = new_habit(
        gen_params=habit_gen_params(RecurringTaskPeriod.WEEKLY),
        repeats_strategy=HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP,
        repeats_in_period_count=3,
    )

    assert habit.repeats_in_period_count == 3
    assert habit.repeats_strategy == HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP


@pytest.mark.parametrize(
    ("period", "strategy", "count", "message"),
    [
        (
            RecurringTaskPeriod.DAILY,
            HabitRepeatsStrategy.ALL_SAME,
            2,
            "daily habits are not allowed",
        ),
        (
            RecurringTaskPeriod.WEEKLY,
            HabitRepeatsStrategy.ALL_SAME,
            1,
            "strictly greater than 1",
        ),
        (RecurringTaskPeriod.WEEKLY, None, 2, "Repeats strategy is required"),
        (
            RecurringTaskPeriod.WEEKLY,
            HabitRepeatsStrategy.ALL_SAME,
            None,
            "Repeats in period count is required",
        ),
    ],
)
def test_a_new_habit_repeats_sensibly(
    period: RecurringTaskPeriod,
    strategy: HabitRepeatsStrategy | None,
    count: int | None,
    message: str,
) -> None:
    """Not daily, more than once, and with both a count and a strategy."""
    with pytest.raises(InputValidationError, match=message):
        new_habit(
            gen_params=habit_gen_params(period),
            repeats_strategy=strategy,
            repeats_in_period_count=count,
        )


def test_updating_changes_only_what_is_asked() -> None:
    """The rest of the habit stays as it was."""
    habit = new_habit()

    updated = update_habit(habit, name=HabitName("Read two books"), is_key=True)

    assert updated.name == HabitName("Read two books")
    assert updated.is_key
    assert updated.gen_params == habit.gen_params
    assert updated.aspect_ref_id == habit.aspect_ref_id
    assert updated.version == habit.version + 1


def test_the_period_of_a_habit_cannot_change() -> None:
    """A habit of another period is another habit."""
    habit = new_habit()

    with pytest.raises(InputValidationError, match="period cannot be changed"):
        update_habit(habit, gen_params=habit_gen_params(RecurringTaskPeriod.DAILY))


def test_the_rest_of_how_tasks_are_made_can_change() -> None:
    """Gen params of the same period are taken."""
    habit = new_habit()
    gen_params = habit_gen_params(RecurringTaskPeriod.WEEKLY)

    updated = update_habit(habit, gen_params=gen_params)

    assert updated.gen_params == gen_params


def test_repeats_are_changed_together() -> None:
    """A count and a strategy, both or neither."""
    habit = new_habit(gen_params=habit_gen_params(RecurringTaskPeriod.WEEKLY))

    updated = update_habit(
        habit,
        repeats_in_period_count=2,
        repeats_strategy=HabitRepeatsStrategy.ALL_SAME,
    )
    assert updated.repeats_in_period_count == 2

    with pytest.raises(InputValidationError, match="Repeats in period count"):
        update_habit(habit, repeats_strategy=HabitRepeatsStrategy.ALL_SAME)
    with pytest.raises(InputValidationError, match="Repeats strategy is required"):
        update_habit(habit, repeats_in_period_count=2)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        (
            {"repeats_in_period_count": 2, "repeats_strategy": None},
            "Repeats strategy is required",
        ),
        (
            {
                "repeats_in_period_count": None,
                "repeats_strategy": HabitRepeatsStrategy.ALL_SAME,
            },
            "Repeats in period count is required",
        ),
        (
            {
                "repeats_in_period_count": 1,
                "repeats_strategy": HabitRepeatsStrategy.ALL_SAME,
            },
            "strictly greater than 1",
        ),
    ],
)
def test_changed_repeats_must_make_sense(changes: dict[str, Any], message: str) -> None:
    """Both set, or both cleared, and more than once."""
    habit = new_habit(gen_params=habit_gen_params(RecurringTaskPeriod.WEEKLY))

    with pytest.raises(InputValidationError, match=message):
        update_habit(habit, **changes)


def test_a_daily_habit_cannot_be_made_to_repeat() -> None:
    """There is only one of a day."""
    habit = new_habit(gen_params=habit_gen_params(RecurringTaskPeriod.DAILY))

    with pytest.raises(InputValidationError, match="daily habits are not allowed"):
        update_habit(
            habit,
            repeats_in_period_count=2,
            repeats_strategy=HabitRepeatsStrategy.ALL_SAME,
        )


def test_repeats_can_be_cleared() -> None:
    """Both at once."""
    habit = new_habit(
        gen_params=habit_gen_params(RecurringTaskPeriod.WEEKLY),
        repeats_strategy=HabitRepeatsStrategy.ALL_SAME,
        repeats_in_period_count=2,
    )

    updated = update_habit(habit, repeats_in_period_count=None, repeats_strategy=None)

    assert updated.repeats_in_period_count is None
    assert updated.repeats_strategy is None


def test_suspending_and_unsuspending() -> None:
    """Suspending is undone by unsuspending, and both do nothing twice."""
    habit = new_habit()

    suspended = habit.suspend(make_domain_context())
    assert suspended.suspended
    assert suspended.suspend(make_domain_context()) is suspended

    unsuspended = suspended.unsuspend(make_domain_context())
    assert not unsuspended.suspended
    assert unsuspended.unsuspend(make_domain_context()) is unsuspended


def test_changing_the_stack() -> None:
    """Joining one, and doing nothing when it is the same."""
    habit = new_habit()

    joined = habit.change_stack(make_domain_context(), EntityId("7"))
    assert joined.stack_ref_id == EntityId("7")
    assert joined.change_stack(make_domain_context(), EntityId("7")) is joined
    assert joined.change_stack(make_domain_context(), None).stack_ref_id is None


def test_a_habit_generates_in_a_time_plan() -> None:
    """A weekly one, in the week it is for."""
    habit = new_habit()

    assert habit.would_generate_in_time_plan(TODAY, ADate.from_components(2026, 6, 21))


def test_a_suspended_habit_generates_nothing() -> None:
    """Gen skips a suspended habit, whatever its schedule."""
    habit = new_habit(suspended=True)

    assert not habit.would_generate_in_time_plan(
        TODAY, ADate.from_components(2026, 6, 21)
    )


def test_the_update_action_for_nothing_changes_nothing() -> None:
    """All do-nothing actions leave the values alone."""
    habit = new_habit()

    same = habit.update(
        make_domain_context(),
        **{
            name: UpdateAction.do_nothing()
            for name in (
                "name",
                "aspect_ref_id",
                "chapter_ref_id",
                "goal_ref_id",
                "stack_ref_id",
                "is_key",
                "gen_params",
                "scheduling_params",
                "repeats_in_period_count",
                "repeats_strategy",
                "suspended",
            )
        },
    )

    assert same.name == habit.name
    assert same.gen_params == habit.gen_params
    assert same.suspended == habit.suspended


def test_a_new_habit_is_in_sync_with_its_first_tasks() -> None:
    """They are made from what it is when it is created."""
    habit = new_habit()

    assert habit.sync_pending_since is None
    assert not habit.is_sync_pending
    assert habit.synced.same_values_as(habit.sync_values())
    assert habit.synced.synced_time == DEFAULT_TEST_TIME


def test_a_change_its_tasks_copy_leaves_it_pending_from_then() -> None:
    """Its name, key, gen params and repeats are what its tasks are made from."""
    habit = new_habit()

    renamed = update_habit(habit, name=HabitName("Read two books"))
    keyed = update_habit(habit, is_key=True)
    urgent = update_habit(
        habit,
        gen_params=dataclasses.replace(habit.gen_params, eisen=Eisen.URGENT),
    )

    for changed in (renamed, keyed, urgent):
        assert changed.sync_pending_since == DEFAULT_TEST_TIME
    assert renamed.synced == habit.synced


def test_it_stays_pending_from_the_first_change_until_it_is_back() -> None:
    """A second change keeps the first time; undoing them all is in sync again."""
    habit = new_habit()
    later = make_domain_context(DEFAULT_TEST_TIME.add_minutes(5))

    once = update_habit(habit, name=HabitName("Read two books"))
    twice = once.update(
        later,
        **_only(is_key=UpdateAction.change_to(True)),
    )
    back = twice.update(
        later,
        **_only(
            name=UpdateAction.change_to(HabitName("Read a book")),
            is_key=UpdateAction.change_to(False),
        ),
    )

    assert twice.sync_pending_since == DEFAULT_TEST_TIME
    assert back.sync_pending_since is None


def test_a_change_its_tasks_do_not_copy_leaves_it_in_sync() -> None:
    """Its calendar and life plan are not on its tasks."""
    habit = new_habit()

    changed = update_habit(
        habit,
        aspect_ref_id=EntityId("7"),
        scheduling_params=build_scheduling_params(None, 45, 2, Difficulty.EASY),
    )

    assert changed.sync_pending_since is None


def test_marking_it_synced_takes_what_it_is_now() -> None:
    """And it is no longer pending; marking it again changes nothing."""
    habit = update_habit(new_habit(), name=HabitName("Read two books"))
    later = make_domain_context(DEFAULT_TEST_TIME.add_minutes(5))

    synced = habit.mark_synced(later)

    assert synced.sync_pending_since is None
    assert synced.synced.name == HabitName("Read two books")
    assert synced.synced.synced_time == later.action_timestamp
    assert synced.mark_synced(later) is synced


def _only(**changes: UpdateAction[Any]) -> dict[str, UpdateAction[Any]]:
    """Every argument of `Habit.update`, doing nothing but what is given."""
    actions: dict[str, UpdateAction[Any]] = {
        name: UpdateAction.do_nothing()
        for name in (
            "name",
            "aspect_ref_id",
            "chapter_ref_id",
            "goal_ref_id",
            "stack_ref_id",
            "is_key",
            "gen_params",
            "scheduling_params",
            "repeats_in_period_count",
            "repeats_strategy",
            "suspended",
        )
    }
    actions.update(changes)
    return actions
