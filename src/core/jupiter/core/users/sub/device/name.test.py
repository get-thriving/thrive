"""Tests for the name of a device."""

import pytest
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.core.users.sub.device.name import DeviceName
from jupiter.framework.errors import InputValidationError


def test_a_name_is_kept_as_it_is() -> None:
    """Words, as for any other name."""
    name = DeviceName("Chrome on Windows")

    assert stored(name) == "Chrome on Windows"
    assert stored_and_read_back(name) == name


def test_a_device_has_a_name() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(DeviceName, "   ")
