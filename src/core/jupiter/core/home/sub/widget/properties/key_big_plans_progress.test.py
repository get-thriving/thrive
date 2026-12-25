"""Tests for the properties of a key big plans progress widget."""

import pytest
from jupiter.core.home.sub.widget.properties.key_big_plans_progress import (
    KeyBigPlansProgressHomeWidgetProperties,
)
from jupiter.core.testing.codecs import read, stored
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


def _big_plans(*ref_ids: str) -> KeyBigPlansProgressHomeWidgetProperties:
    return KeyBigPlansProgressHomeWidgetProperties.new([EntityId(r) for r in ref_ids])


def test_the_big_plans_are_kept() -> None:
    """As they are given."""
    properties = _big_plans("3", "1")

    assert properties.kind == "key-big-plans-progress"
    assert properties.big_plan_ref_ids == [EntityId("3"), EntityId("1")]


def test_they_are_stored_with_integer_ids() -> None:
    """The database holds ids as integers, which the migration relies on."""
    assert stored(_big_plans("3", "1")) == {
        "kind": "key-big-plans-progress",
        "big_plan_ref_ids": [3, 1],
    }
    assert read(KeyBigPlansProgressHomeWidgetProperties, stored(_big_plans("2"))) == (
        _big_plans("2")
    )


def test_the_same_big_plan_cannot_appear_twice() -> None:
    """Showing a big plan twice in one widget makes no sense."""
    with pytest.raises(InputValidationError, match="only appear once"):
        _big_plans("1", "2", "1")
