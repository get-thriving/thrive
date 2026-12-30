"""Tests for the id a device goes by."""

import pytest
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.core.users.sub.device.device_id import DeviceId
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("raw", ["0b8f1c1e-8b0e-4b57-9f0e-6f1f1c2d3e4f", "f0" * 32])
def test_a_random_id_and_a_hashed_one_are_ids(raw: str) -> None:
    """The first is a browser's, and the second an app's."""
    device_id = DeviceId(raw)

    assert str(device_id) == raw
    assert stored(device_id) == raw
    assert stored_and_read_back(device_id) == device_id


@pytest.mark.parametrize(
    "raw", ["", "short", "a" * 65, "spaces are not allowed", "é" * 20]
)
def test_anything_else_is_not_an_id(raw: str) -> None:
    """Too short, too long, or with something else in it."""
    with pytest.raises(InputValidationError):
        DeviceId(raw)
