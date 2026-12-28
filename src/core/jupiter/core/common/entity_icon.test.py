"""Tests for the emoji an entity is shown with."""

from typing import Any, cast

import pytest
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.core.testing.world import realm_codec_registry
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import (
    DatabaseRealm,
    Realm,
    RealmDecodingError,
    WebRealm,
)

# As the metrics, smart lists and home tabs have it.
_OPTIONAL_ICON = cast(Any, EntityIcon | None)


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


@pytest.mark.parametrize("raw", ["rocket", "ab", "✅✅"])
def test_what_is_not_one_emoji_is_refused(raw: str) -> None:
    """Words, letters, and two emojis at once."""
    with pytest.raises(InputValidationError, match="Expected an icon"):
        read(EntityIcon, raw)


@pytest.mark.parametrize("realm", [DatabaseRealm, WebRealm])
@pytest.mark.parametrize("raw", ["", " ", None])
def test_an_optional_icon_left_empty_is_none(
    raw: str | None, realm: type[Realm]
) -> None:
    """As the forms send it, and as older rows have it stored."""
    decoder = realm_codec_registry().get_decoder(_OPTIONAL_ICON, realm)

    assert decoder.decode(raw) is None


@pytest.mark.parametrize("realm", [DatabaseRealm, WebRealm])
def test_an_optional_icon_that_is_not_one_emoji_is_refused(
    realm: type[Realm],
) -> None:
    """It is a mistake to tell of, not an icon left empty."""
    decoder = realm_codec_registry().get_decoder(_OPTIONAL_ICON, realm)

    with pytest.raises(InputValidationError, match="Expected an icon"):
        decoder.decode("rocket")


def test_an_icon_that_must_be_there_cannot_be_empty() -> None:
    """Nothing is not an icon."""
    with pytest.raises(RealmDecodingError, match="Expected an icon"):
        read(EntityIcon, "")


def test_an_icon_that_is_not_one_emoji_cannot_be_made() -> None:
    """Not only when read: the value checks itself."""
    with pytest.raises(InputValidationError, match="Expected an icon"):
        EntityIcon("rocket")
