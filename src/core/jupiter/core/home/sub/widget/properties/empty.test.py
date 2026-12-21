"""Tests for the properties of a widget with nothing to configure."""

from jupiter.core.home.sub.widget.properties.empty import EmptyHomeWidgetProperties
from jupiter.core.testing.codecs import stored_and_read_back


def test_there_is_only_the_kind() -> None:
    """And it is kept as it is."""
    properties = EmptyHomeWidgetProperties.new()

    assert properties.kind == "empty"
    assert stored_and_read_back(properties) == properties
