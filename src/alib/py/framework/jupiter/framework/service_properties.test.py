"""Tests for the properties of a service."""

import dataclasses

import pytest
from jupiter.framework.service_properties import (
    ServiceProperties,
    UnavailableForServiceError,
)


def test_service_properties_hold_nothing_of_their_own() -> None:
    """A service adds what it needs."""
    assert dataclasses.fields(ServiceProperties) == ()
    assert ServiceProperties() == ServiceProperties()


def test_service_properties_cannot_be_changed() -> None:
    """They are fixed for the life of a service."""
    with pytest.raises(dataclasses.FrozenInstanceError):
        ServiceProperties().anything = 1  # type: ignore[attr-defined]


def test_an_action_a_service_does_not_allow_is_an_error_of_its_own() -> None:
    """So it can be answered as such."""
    with pytest.raises(UnavailableForServiceError, match="not this one"):
        raise UnavailableForServiceError("not this one")
