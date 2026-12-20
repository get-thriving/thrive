"""Tests for the errors about aspects."""

from jupiter.core.apps.life_plan.sub.aspects.errors import AspectInSignificantUseError


def test_an_aspect_in_use_is_an_error_with_its_reason() -> None:
    """The reason is its message."""
    error = AspectInSignificantUseError("Three big plans use it")

    assert isinstance(error, Exception)
    assert str(error) == "Three big plans use it"
