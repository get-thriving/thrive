"""Tests for the chore entity."""

import dataclasses

import pytest
from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.testing.builders import (
    chore_gen_params,
    new_chore,
    update_chore,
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

# The tests' time is 2026-06-15.
TODAY = ADate.from_components(2026, 6, 15)


def test_a_new_chore_starts_today_without_a_start_date() -> None:
    """A chore with no start date is active from the day it is made."""
    chore = new_chore()

    assert chore.start_at_date == TODAY
    assert chore.end_at_date is None
    assert not chore.archived


def test_a_new_chore_starts_on_the_day_it_is_for_the_user() -> None:
    """Which may be another than that of the time it is made at."""
    yesterday = ADate.from_components(2026, 6, 14)

    assert new_chore(today=yesterday).start_at_date == yesterday


def test_a_new_chore_must_start_before_it_ends() -> None:
    """The start of a chore has to come before its end."""
    with pytest.raises(InputValidationError, match="is after"):
        new_chore(
            start_at_date=ADate.from_components(2026, 7, 1),
            end_at_date=ADate.from_components(2026, 7, 1),
        )


def test_a_new_chore_cannot_have_ended_already() -> None:
    """Without a start date, an end date in the past makes no sense."""
    with pytest.raises(InputValidationError, match="is before"):
        new_chore(end_at_date=ADate.from_components(2026, 6, 14))


def test_updating_changes_only_what_is_asked() -> None:
    """What is not changed stays as it was."""
    chore = new_chore()

    updated = update_chore(chore, name=ChoreName("Feed the cat"), is_key=True)

    assert updated.name == ChoreName("Feed the cat")
    assert updated.is_key
    assert updated.gen_params == chore.gen_params
    assert updated.start_at_date == chore.start_at_date


def test_the_period_of_a_chore_cannot_change() -> None:
    """A chore of another period is another chore."""
    chore = new_chore()

    with pytest.raises(InputValidationError, match="period cannot be changed"):
        update_chore(chore, gen_params=chore_gen_params(RecurringTaskPeriod.DAILY))


def test_an_update_cannot_end_a_chore_before_it_starts() -> None:
    """The dates are checked together, whichever of them changes."""
    chore = new_chore()

    with pytest.raises(InputValidationError, match="is after end date"):
        update_chore(chore, end_at_date=TODAY)


def test_suspending_and_unsuspending() -> None:
    """Suspending is undone by unsuspending, and both do nothing twice."""
    chore = new_chore()

    suspended = chore.suspend(make_domain_context())
    assert suspended.suspended
    assert suspended.suspend(make_domain_context()) is suspended

    unsuspended = suspended.unsuspend(make_domain_context())
    assert not unsuspended.suspended
    assert unsuspended.unsuspend(make_domain_context()) is unsuspended


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        # The chore runs from 2026-06-15, with no end.
        ((2026, 6, 1), (2026, 6, 14), False),
        ((2026, 6, 1), (2026, 6, 15), True),
        ((2026, 7, 1), (2026, 7, 7), True),
    ],
)
def test_is_in_active_interval_without_an_end(
    start: tuple[int, int, int], end: tuple[int, int, int], expected: bool
) -> None:
    """With no end, an interval overlaps the chore if it ends after it starts."""
    chore = new_chore()

    assert (
        chore.is_in_active_interval(
            ADate.from_components(*start), ADate.from_components(*end)
        )
        is expected
    )


def test_a_suspended_chore_generates_nothing() -> None:
    """Gen skips a suspended chore, whatever its schedule."""
    chore = new_chore(suspended=True)

    assert not chore.would_generate_in_time_plan(
        TODAY, ADate.from_components(2026, 6, 21)
    )


def test_an_update_may_drop_the_end_of_a_chore() -> None:
    """With no end, it goes on."""
    chore = new_chore(end_at_date=ADate.from_components(2026, 7, 1))

    assert update_chore(chore, end_at_date=None).end_at_date is None


def test_changing_the_stack_to_the_same_one_is_no_change() -> None:
    """Another one, or none, is."""
    chore = new_chore(stack_ref_id=EntityId("5"))

    assert chore.change_stack(make_domain_context(), EntityId("5")) is chore
    assert chore.change_stack(make_domain_context(), None).stack_ref_id is None


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        # The chore runs from 2026-06-15 to 2026-06-30.
        ((2026, 6, 1), (2026, 6, 14), False),
        ((2026, 6, 1), (2026, 6, 15), True),
        ((2026, 6, 30), (2026, 7, 7), True),
        ((2026, 7, 1), (2026, 7, 7), False),
    ],
)
def test_is_in_active_interval_with_an_end(
    start: tuple[int, int, int], end: tuple[int, int, int], expected: bool
) -> None:
    """An interval overlaps the chore if it starts or ends in it."""
    chore = new_chore(end_at_date=ADate.from_components(2026, 6, 30))

    assert (
        chore.is_in_active_interval(
            ADate.from_components(*start), ADate.from_components(*end)
        )
        is expected
    )


def test_the_same_period_may_be_given_again() -> None:
    """With other parameters."""
    chore = new_chore()
    params = chore_gen_params(RecurringTaskPeriod.WEEKLY)

    assert update_chore(chore, gen_params=params).gen_params == params


def test_a_chore_that_runs_generates_in_a_plan_of_its_period() -> None:
    """A weekly chore, in a week plan."""
    chore = new_chore()

    assert chore.would_generate_in_time_plan(TODAY, ADate.from_components(2026, 6, 21))


def test_a_new_chore_is_in_sync_with_its_first_tasks() -> None:
    """They are made from what it is when it is created."""
    chore = new_chore()

    assert chore.sync_pending_since is None
    assert not chore.is_sync_pending
    assert chore.synced.same_values_as(chore.sync_values())
    assert chore.synced.synced_time == DEFAULT_TEST_TIME


def test_a_change_its_tasks_copy_leaves_it_pending_from_then() -> None:
    """Its name, key and gen params are what its tasks are made from."""
    chore = new_chore()

    renamed = update_chore(chore, name=ChoreName("Feed the cat"))
    keyed = update_chore(chore, is_key=True)
    urgent = update_chore(
        chore,
        gen_params=dataclasses.replace(chore.gen_params, eisen=Eisen.URGENT),
    )

    for changed in (renamed, keyed, urgent):
        assert changed.sync_pending_since == DEFAULT_TEST_TIME
    assert renamed.synced == chore.synced


def test_it_stays_pending_from_the_first_change_until_it_is_back() -> None:
    """A second change keeps the first time; undoing them all is in sync again."""
    chore = new_chore()
    later = make_domain_context(DEFAULT_TEST_TIME.add_minutes(5))

    once = update_chore(chore, name=ChoreName("Feed the cat"))
    twice = update_chore(once, later, is_key=True)
    back = update_chore(twice, later, name=ChoreName("Water the plants"), is_key=False)

    assert twice.sync_pending_since == DEFAULT_TEST_TIME
    assert back.sync_pending_since is None


def test_a_change_that_only_says_whether_tasks_are_made_leaves_it_in_sync() -> None:
    """Its dates, must do and suspension, its calendar and life plan."""
    chore = new_chore()

    changed = update_chore(
        chore,
        aspect_ref_id=EntityId("7"),
        must_do=True,
        end_at_date=ADate.from_components(2026, 12, 31),
        suspended=True,
        scheduling_params=build_scheduling_params(None, 45, 2, Difficulty.EASY),
    )

    assert changed.sync_pending_since is None


def test_marking_it_synced_takes_what_it_is_now() -> None:
    """And it is no longer pending; marking it again changes nothing."""
    chore = update_chore(new_chore(), name=ChoreName("Feed the cat"))
    later = make_domain_context(DEFAULT_TEST_TIME.add_minutes(5))

    synced = chore.mark_synced(later)

    assert synced.sync_pending_since is None
    assert synced.synced.name == ChoreName("Feed the cat")
    assert synced.synced.synced_time == later.action_timestamp
    assert synced.mark_synced(later) is synced
