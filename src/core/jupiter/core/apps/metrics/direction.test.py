"""Tests for the direction of a metric."""

import pytest
from jupiter.core.apps.metrics.direction import MetricDirection
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.realm.realm import RealmDecodingError


@pytest.mark.parametrize("raw", ["none", "up_is_good", "down_is_good"])
def test_each_direction_is_stored_and_read_back(raw: str) -> None:
    """By its value."""
    value = read(MetricDirection, raw)

    assert value.value == raw
    assert stored_and_read_back(value) == value


def test_an_unknown_direction_is_refused() -> None:
    """Only the known ones are."""
    with pytest.raises(RealmDecodingError):
        read(MetricDirection, "sideways")
