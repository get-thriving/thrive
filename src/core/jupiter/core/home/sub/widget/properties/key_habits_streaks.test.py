"""Tests for the properties of a key habits streaks widget."""

import pytest
from jupiter.core.home.sub.widget.properties.key_habits_streaks import (
    KeyHabitsStreaksHomeWidgetProperties,
)
from jupiter.core.testing.codecs import read, stored
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


def _habits(*ref_ids: str) -> KeyHabitsStreaksHomeWidgetProperties:
    return KeyHabitsStreaksHomeWidgetProperties.new([EntityId(r) for r in ref_ids])


def test_the_habits_keep_their_order() -> None:
    """The widget shows them in this order."""
    properties = _habits("3", "1", "2")

    assert properties.kind == "key-habits-streaks"
    assert properties.habit_ref_ids == [EntityId("3"), EntityId("1"), EntityId("2")]


def test_they_are_stored_with_integer_ids() -> None:
    """The database holds ids as integers, which the migration relies on."""
    assert stored(_habits("3", "1")) == {
        "kind": "key-habits-streaks",
        "habit_ref_ids": [3, 1],
    }
    assert read(KeyHabitsStreaksHomeWidgetProperties, stored(_habits("3", "1"))) == (
        _habits("3", "1")
    )


def test_the_same_habit_cannot_appear_twice() -> None:
    """Showing a habit twice in one widget makes no sense."""
    with pytest.raises(InputValidationError, match="only appear once"):
        _habits("1", "2", "1")
