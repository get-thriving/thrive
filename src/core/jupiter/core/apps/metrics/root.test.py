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


def _update(metric: Metric, ctx_minutes: int = 1, **changes: object) -> Metric:
    actions = {
        name: (
            UpdateAction.change_to(changes[name])
            if name in changes
            else UpdateAction.do_nothing()
        )
        for name in (
            "name",
            "is_key",
            "icon",
            "collection_params",
            "scheduling_params",
            "metric_direction",
        )
    }
    return metric.update(
        make_domain_context(metric.last_modified_time.add_minutes(ctx_minutes)),
        **actions,  # type: ignore[arg-type]
    )


def test_a_new_metric_is_in_sync() -> None:
    """Its first tasks are made from what it is."""
    metric = Metric.new_metric(
        make_domain_context(),
        metric_collection_ref_id=EntityId("1"),
        name=MetricName("Weight"),
        is_key=False,
        icon=None,
        collection_params=_WEEKLY,
        scheduling_params=SchedulingParams.not_schedulable(),
        metric_unit=None,
        metric_direction=MetricDirection.UP_IS_GOOD,
    )

    assert not metric.is_sync_pending
    assert metric.synced.same_values_as(metric.sync_values())
    assert metric.synced.collection_params == _WEEKLY


def test_a_change_its_tasks_copy_waits_for_a_sync_from_when_it_was_made() -> None:
    """A second change keeps the time of the first."""
    metric = _update(_a_metric(), collection_params=_WEEKLY)
    again = _update(metric, name=MetricName("Body weight"))

    assert metric.is_sync_pending
    assert again.sync_pending_since == metric.sync_pending_since


def test_a_change_back_is_in_sync() -> None:
    """Nothing is left for the tasks to catch up with."""
    metric = _update(_a_metric(), collection_params=_WEEKLY)

    assert not _update(metric, collection_params=None).is_sync_pending


def test_a_name_without_collection_is_nothing_to_sync() -> None:
    """With no tasks, the name is not on any."""
    assert not _update(_a_metric(), name=MetricName("Body weight")).is_sync_pending


def test_marking_it_synced_takes_what_it_is() -> None:
    """And it waits no more; marking it again changes nothing."""
    metric = _update(_a_metric(), collection_params=_WEEKLY)

    synced = metric.mark_synced(
        make_domain_context(metric.last_modified_time.add_minutes(5))
    )

    assert not synced.is_sync_pending
    assert synced.synced.collection_params == _WEEKLY
    assert synced.mark_synced(make_domain_context()) is synced
