"""Tests for the emoji an entity is shown with."""

import pytest
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("raw", ["✅", "👍🏽", "🇬🇧"])
def test_goes_to_the_database_and_back(raw: str) -> None:
    """With skin tones and flags, which are more than one code point."""
    icon = read(EntityIcon, raw)

    assert stored(icon) == raw
    assert stored_and_read_back(icon) == icon
    assert str(icon) == raw


def test_an_emoji_can_be_given_by_its_name() -> None:
    """`:rocket:` is the rocket."""
    assert read(EntityIcon, ":rocket:") == EntityIcon("🚀")


def test_is_read_without_the_spaces_around_it() -> None:
    """As typed."""
    assert read(EntityIcon, " 🚀 ") == EntityIcon("🚀")


@pytest.mark.parametrize("raw", ["rocket", "ab", "✅✅", ""])
def test_what_is_not_one_emoji_is_refused(raw: str) -> None:
    """Words, letters, and two emojis at once."""
    with pytest.raises(InputValidationError, match="Expected an icon"):
        read(EntityIcon, raw)


def test_an_icon_that_is_not_one_emoji_cannot_be_made() -> None:
    """Not only when read: the value checks itself."""
    with pytest.raises(InputValidationError, match="Expected an icon"):
        EntityIcon("rocket")
