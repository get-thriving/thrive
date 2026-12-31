"""Tests for what a chore's tasks were last made from."""

import dataclasses

from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.testing.builders import new_chore
from jupiter.core.common.eisen import Eisen


def test_the_same_values_are_the_same_whenever_taken() -> None:
    """The time it was taken is not one of its values."""
    state = new_chore().synced

    assert state.same_values_as(
        dataclasses.replace(state, synced_time=state.synced_time.add_minutes(9))
    )


def test_any_value_that_differs_makes_it_differ() -> None:
    """Each of the fields its tasks are made from."""
    state = new_chore().synced

    for changed in (
        dataclasses.replace(state, name=ChoreName("Feed the cat")),
        dataclasses.replace(state, is_key=True),
        dataclasses.replace(
            state, gen_params=dataclasses.replace(state.gen_params, eisen=Eisen.URGENT)
        ),
    ):
        assert not state.same_values_as(changed)
