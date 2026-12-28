"""Tests for what a habit's tasks were last made from."""

import dataclasses

from jupiter.core.apps.habits.repeats_strategy import HabitRepeatsStrategy
from jupiter.core.apps.habits.sub.habit.name import HabitName
from jupiter.core.apps.habits.testing.builders import new_habit
from jupiter.core.common.eisen import Eisen


def test_the_same_values_are_the_same_whenever_taken() -> None:
    """The time it was taken is not one of its values."""
    state = new_habit().synced

    assert state.same_values_as(
        dataclasses.replace(state, synced_time=state.synced_time.add_minutes(9))
    )


def test_any_value_that_differs_makes_it_differ() -> None:
    """Each of the fields its tasks are made from."""
    state = new_habit().synced

    for changed in (
        dataclasses.replace(state, name=HabitName("Swim")),
        dataclasses.replace(state, is_key=True),
        dataclasses.replace(
            state, gen_params=dataclasses.replace(state.gen_params, eisen=Eisen.URGENT)
        ),
        dataclasses.replace(
            state,
            repeats_strategy=HabitRepeatsStrategy.ALL_SAME,
            repeats_in_period_count=2,
        ),
    ):
        assert not state.same_values_as(changed)
