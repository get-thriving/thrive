"""Tests for a metric."""

from jupiter.core.apps.metrics.direction import MetricDirection
from jupiter.core.apps.metrics.name import MetricName
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.unit import MetricUnit
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction

_WEEKLY = RecurringTaskGenParams(
    period=RecurringTaskPeriod.WEEKLY,
    eisen=Eisen.REGULAR,
    difficulty=Difficulty.EASY,
    actionable_from_day=None,
    actionable_from_month=None,
    due_at_day=None,
    due_at_month=None,
    skip_rule=None,
)


def _a_metric() -> Metric:
    return Metric.new_metric(
        make_domain_context(),
        metric_collection_ref_id=EntityId("1"),
        name=MetricName("Weight"),
        is_key=False,
        icon=None,
        collection_params=None,
        scheduling_params=SchedulingParams.not_schedulable(),
        metric_unit=MetricUnit.WEIGHT,
        metric_direction=MetricDirection.DOWN_IS_GOOD,
    )


def test_a_new_metric_is_what_it_was_made_of() -> None:
    """In its collection, with its unit and direction, and no collection."""
    metric = _a_metric()

    assert metric.metric_collection.ref_id == EntityId("1")
    assert metric.name == MetricName("Weight")
    assert metric.collection_params is None
    assert metric.metric_unit == MetricUnit.WEIGHT
    assert metric.metric_direction == MetricDirection.DOWN_IS_GOOD


def test_an_update_changes_only_what_it_names() -> None:
    """The unit stays what it was made with."""
    metric = _a_metric()

    updated = metric.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        is_key=UpdateAction.change_to(True),
        icon=UpdateAction.change_to(EntityIcon("⚖️")),
        collection_params=UpdateAction.change_to(_WEEKLY),
        scheduling_params=UpdateAction.do_nothing(),
        metric_direction=UpdateAction.change_to(MetricDirection.UP_IS_GOOD),
    )

    assert updated.name == metric.name
    assert updated.is_key
    assert updated.icon == EntityIcon("⚖️")
    assert updated.collection_params == _WEEKLY
    assert updated.scheduling_params == metric.scheduling_params
    assert updated.metric_unit == MetricUnit.WEIGHT
    assert updated.metric_direction == MetricDirection.UP_IS_GOOD
