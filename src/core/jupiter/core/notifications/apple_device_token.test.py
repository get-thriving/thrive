"""Tests for the tokens of Apple devices."""

import pytest
from jupiter.core.notifications.apple_device_token import AppleDeviceToken
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("length", [32, 80], ids=["an iPhone", "a simulator"])
def test_a_token_is_always_written_the_same_way(length: int) -> None:
    """The app gives it in capitals."""
    assert AppleDeviceToken.from_raw("0A" * length).the_token == "0a" * length


@pytest.mark.parametrize(
    "raw",
    ["", "0a1b", "0a1" * 21, "zz" * 32, "0a" * 101, f"{'0a' * 31}/.", "0a\n" * 32],
)
def test_what_is_no_token_is_refused(raw: str) -> None:
    """A path that would lead elsewhere above all."""
    with pytest.raises(InputValidationError):
        AppleDeviceToken.from_raw(raw)


def test_it_is_not_shown() -> None:
    """In a log, say."""
    token = AppleDeviceToken.from_raw("0a" * 32)

    assert repr(token) == 'AppleDeviceToken("****************")'
    assert str(token) == "****************"
