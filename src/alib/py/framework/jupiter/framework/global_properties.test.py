"""Tests for what the global properties of an app must say."""

import pytest
from jupiter.framework.global_properties import (
    GlobalProperties,
    UnavailableGloballyError,
)
from jupiter.framework.testing.sample_properties import SampleGlobalProperties


def test_global_properties_say_what_they_allow() -> None:
    """That is all they must say."""
    assert GlobalProperties.__abstractmethods__ == {"allows"}


def test_global_properties_that_say_it_can_be_made() -> None:
    """The sample ones allow everything."""
    assert SampleGlobalProperties().allows(None, None)


def test_an_action_the_global_properties_do_not_allow_is_an_error_of_its_own() -> None:
    """So the app forms can answer it as such."""
    with pytest.raises(UnavailableGloballyError, match="closed"):
        raise UnavailableGloballyError("closed")
