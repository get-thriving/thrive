"""Tests for the properties of an initiative widget."""

from jupiter.core.home.sub.widget.properties.initiative import (
    InitiativeHomeWidgetProperties,
)
from jupiter.core.testing.codecs import read, stored
from jupiter.framework.base.entity_id import EntityId


def test_it_is_stored_with_an_integer_id() -> None:
    """The database holds ids as integers."""
    properties = InitiativeHomeWidgetProperties.new(EntityId("3"))

    assert stored(properties) == {"kind": "initiative", "initiative_ref_id": 3}
    assert read(InitiativeHomeWidgetProperties, stored(properties)) == properties


def test_there_may_be_none_chosen() -> None:
    """As in a new widget."""
    properties = InitiativeHomeWidgetProperties.new(None)

    assert stored(properties) == {"kind": "initiative", "initiative_ref_id": None}
    assert read(InitiativeHomeWidgetProperties, stored(properties)) == properties
