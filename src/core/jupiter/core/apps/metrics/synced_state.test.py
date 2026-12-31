"""Tests for what a metric's tasks were last made from."""

import dataclasses

from jupiter.core.apps.metrics.name import MetricName
from jupiter.core.apps.metrics.synced_state import MetricSyncedState
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.domain_context import make_domain_context

_DAILY = RecurringTaskGenParams(
    period=RecurringTaskPeriod.DAILY,
    eisen=Eisen.REGULAR,
    difficulty=Difficulty.EASY,
    actionable_from_day=None,
    actionable_from_month=None,
    due_at_day=None,
    due_at_month=None,
    skip_rule=None,
)


def _state(collection_params: RecurringTaskGenParams | None) -> MetricSyncedState:
    return MetricSyncedState(
        name=MetricName("Weight"),
        collection_params=collection_params,
        synced_time=make_domain_context().action_timestamp,
    )


def test_the_same_values_are_the_same_whenever_taken() -> None:
    """The time it was taken is not one of its values."""
    state = _state(_DAILY)

    assert state.same_values_as(
        dataclasses.replace(state, synced_time=state.synced_time.add_minutes(9))
    )


def test_any_value_that_differs_makes_it_differ() -> None:
    """The name and the collection params."""
    state = _state(_DAILY)

    for changed in (
        dataclasses.replace(state, name=MetricName("Body weight")),
        dataclasses.replace(state, collection_params=None),
        dataclasses.replace(
            state, collection_params=dataclasses.replace(_DAILY, eisen=Eisen.URGENT)
        ),
    ):
        assert not state.same_values_as(changed)


def test_without_collection_the_name_does_not_count() -> None:
    """There are no tasks for it to be on."""
    state = _state(None)

    assert state.same_values_as(
        dataclasses.replace(state, name=MetricName("Body weight"))
    )
