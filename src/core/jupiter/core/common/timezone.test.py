"""Tests for the timezone."""

import pytest
from jupiter.core.common.timezone import UTC, Timezone
from jupiter.core.testing.codecs import read, stored
from jupiter.framework.errors import InputValidationError


def test_creation() -> None:
    timezone = Timezone("Europe/Paris")
    assert str(timezone) == "Europe/Paris"


def test_utc() -> None:
    assert str(UTC) == "UTC"


def test_is_ordered_by_its_name() -> None:
    """And is compared only with its own kind."""
    assert Timezone("Europe/London") < Timezone("Europe/Paris")
    with pytest.raises(Exception, match="Cannot compare"):
        assert Timezone("Europe/London") < "Europe/Paris"


def test_is_stored_by_its_name_and_read_back_trimmed() -> None:
    """A name that is not a timezone is refused."""
    assert stored(Timezone("Europe/Paris")) == "Europe/Paris"
    assert read(Timezone, " Europe/Paris ") == Timezone("Europe/Paris")
    with pytest.raises(InputValidationError, match="Invalid timezone"):
        read(Timezone, "Nowhere/Atall")
