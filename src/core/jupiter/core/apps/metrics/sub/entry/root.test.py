"""Tests for an entry of a metric."""

from jupiter.core.apps.metrics.sub.entry.root import MetricEntry
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _an_entry() -> MetricEntry:
    return MetricEntry.new_metric_entry(
        make_domain_context(),
        metric_ref_id=EntityId("1"),
        collection_time=ADate.from_str("2026-06-14"),
        value=70.5,
    )


def test_a_new_entry_is_named_after_its_day_and_value() -> None:
    """In its metric."""
    entry = _an_entry()

    assert entry.metric.ref_id == EntityId("1")
    assert entry.collection_time == ADate.from_str("2026-06-14")
    assert entry.value == 70.5
    assert str(entry.name) == "Entry for 2026-06-14 value=70.5"


def test_an_update_renames_it_after_what_it_now_is() -> None:
    """Changing only the value keeps the day."""
    entry = _an_entry()

    updated = entry.update(
        make_domain_context(),
        collection_time=UpdateAction.do_nothing(),
        value=UpdateAction.change_to(69.0),
    )

    assert updated.collection_time == entry.collection_time
    assert updated.value == 69.0
    assert str(updated.name) == "Entry for 2026-06-14 value=69.0"


def test_a_name_is_built_from_a_day_and_a_value() -> None:
    """The same way for every entry."""
    name = MetricEntry.build_name(ADate.from_str("2026-01-02"), 3)

    assert str(name) == "Entry for 2026-01-02 value=3"
