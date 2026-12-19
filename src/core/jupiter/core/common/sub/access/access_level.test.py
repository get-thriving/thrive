"""Tests for the level of access a user has to a shared entity."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.testing.codecs import read, stored_and_read_back

_READER = AccessLevel.READER
_COMMENTER = AccessLevel.COMMENTER
_WRITER = AccessLevel.WRITER
_OWNER = AccessLevel.OWNER
_ORDER = [_READER, _COMMENTER, _WRITER, _OWNER]


@pytest.mark.parametrize("level", _ORDER)
@pytest.mark.parametrize("required", _ORDER)
def test_a_level_allows_itself_and_the_weaker_ones(
    level: AccessLevel, required: AccessLevel
) -> None:
    """Reader, then commenter, then writer, then owner."""
    assert level.allows(required) is (_ORDER.index(level) >= _ORDER.index(required))


@pytest.mark.parametrize("level", _ORDER)
@pytest.mark.parametrize("other", _ORDER)
def test_a_level_is_strictly_stronger_than_the_weaker_ones_only(
    level: AccessLevel, other: AccessLevel
) -> None:
    """Not than itself."""
    assert level.is_strictly_stronger_than(other) is (
        _ORDER.index(level) > _ORDER.index(other)
    )


@pytest.mark.parametrize(
    ("level", "invitable"),
    [(_READER, True), (_COMMENTER, True), (_WRITER, True), (_OWNER, False)],
)
def test_everyone_but_an_owner_can_be_invited(
    level: AccessLevel, invitable: bool
) -> None:
    """An entity has one owner, the user who made it."""
    assert level.is_invitable is invitable


@pytest.mark.parametrize("level", _ORDER)
def test_a_level_is_stored_and_read_back(level: AccessLevel) -> None:
    """As its value."""
    assert stored_and_read_back(level) == level


def test_a_level_is_read_from_its_value() -> None:
    """Whatever the case."""
    assert read(AccessLevel, "writer") == _WRITER
