"""Tests for the unit of a metric."""

import pytest
from jupiter.core.apps.metrics.unit import MetricUnit
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.realm.realm import RealmDecodingError


@pytest.mark.parametrize("raw", ["count", "money", "weight"])
def test_each_unit_is_stored_and_read_back(raw: str) -> None:
    """By its value."""
    value = read(MetricUnit, raw)

    assert value.value == raw
    assert stored_and_read_back(value) == value


def test_an_unknown_unit_is_refused() -> None:
    """Only the known ones are."""
    with pytest.raises(RealmDecodingError):
        read(MetricUnit, "sideways")
