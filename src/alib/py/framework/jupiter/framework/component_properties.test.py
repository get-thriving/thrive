"""Tests for what a component of an app must say about itself."""

import pytest
from jupiter.framework.component_properties import (
    ComponentProperties,
    UnavailableForComponentError,
)
from jupiter.framework.testing.sample_context import (
    SAMPLE_EVENT_SOURCE,
    SampleComponentProperties,
)


def test_a_component_says_what_it_allows_and_what_its_events_come_from() -> None:
    """Those are what every component must say."""
    assert ComponentProperties.__abstractmethods__ == {"allows", "as_event_source"}


def test_a_component_that_says_them_can_be_made() -> None:
    """The sample component allows everything, as the framework's tests' source."""
    component = SampleComponentProperties()

    assert component.allows(None, None)
    assert component.as_event_source() == SAMPLE_EVENT_SOURCE


def test_an_action_a_component_does_not_allow_is_an_error_of_its_own() -> None:
    """So the app forms can answer it as such."""
    with pytest.raises(UnavailableForComponentError, match="not here"):
        raise UnavailableForComponentError("not here")
