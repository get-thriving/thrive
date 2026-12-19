"""Tests for the value objects."""

import dataclasses

import pytest
from jupiter.framework.errors import InputValidationError
from jupiter.framework.value import (
    AtomicValue,
    CompositeValue,
    EnumValue,
    SecretValue,
    enum_value,
    hashable_value,
    secret_value,
    value,
)

_SECRET = "hunter2"  # nosec B105


@value
class _Even(AtomicValue[int]):
    """An even number."""

    the_int: int

    def _validate(self) -> None:
        if self.the_int % 2 != 0:
            raise InputValidationError("Not even")


@hashable_value
class _Point(CompositeValue):
    """Two numbers together."""

    x: int
    y: int

    def _validate(self) -> None:
        if self.x < 0:
            raise InputValidationError("Negative x")


@enum_value
class _Colour(EnumValue):
    """Some colours."""

    RED = "red"
    GREEN = "green"


@secret_value
class _Password(SecretValue):
    """A secret."""

    password_raw: str


def test_an_atomic_value_validates_when_built() -> None:
    """A bad value cannot be made."""
    assert _Even(2).the_int == 2
    with pytest.raises(InputValidationError):
        _Even(3)


def test_values_are_frozen() -> None:
    """A value never changes once made."""
    with pytest.raises(dataclasses.FrozenInstanceError):
        _Even(2).the_int = 4  # type: ignore[misc]


def test_the_base_type_is_the_primitive_wrapped() -> None:
    """The type parameter of an atomic value says what it wraps."""
    assert _Even.base_type_hack() is int


def test_a_composite_value_validates_when_built() -> None:
    """A bad composite cannot be made either."""
    assert _Point(1, 2) == _Point(1, 2)
    with pytest.raises(InputValidationError):
        _Point(-1, 2)


def test_hashable_values_are_keys() -> None:
    """Equal values are one key."""
    assert len({_Point(1, 2), _Point(1, 2), _Point(2, 1)}) == 2


def test_an_enum_value_lists_and_shows_its_values() -> None:
    """The values are the strings stored."""
    assert _Colour.get_all_values() == ["red", "green"]
    assert str(_Colour.RED) == "red"


def test_a_secret_does_not_show_itself() -> None:
    """Printing or logging a secret shows stars."""
    secret = _Password(_SECRET)

    assert _SECRET not in str(secret)
    assert _SECRET not in repr(secret)
    assert repr(secret) == '_Password("****************")'
    assert secret.password_raw == _SECRET
