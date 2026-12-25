"""Tests for reading the type arguments of generic bases."""

from typing import Generic, TypeVar

from jupiter.framework.utils.type_args import first_type_args, type_args_given_to

_A = TypeVar("_A")
_B = TypeVar("_B")


class _Mixin:
    pass


class _Pair(Generic[_A, _B]):
    pass


class _Other(Generic[_A]):
    pass


class _IntStr(_Mixin, _Other[bytes], _Pair[int, str]):
    pass


class _Below(_IntStr):
    pass


def test_the_first_base_with_arguments_gives_them() -> None:
    """A base with none, as a mixin, is passed over."""
    assert first_type_args(_IntStr) == (bytes,)


def test_a_class_with_no_generic_base_has_no_arguments() -> None:
    """A plain class has none."""
    assert first_type_args(_Mixin) == ()


def test_a_class_that_names_no_generic_base_has_its_parents_arguments() -> None:
    """A use case made by deriving from another one takes the same args."""
    assert first_type_args(_Below) == (bytes,)


def test_the_arguments_given_to_a_base_are_found_from_below() -> None:
    """The class, or one above it, gives them; other generic bases are passed over."""
    assert type_args_given_to(_IntStr, _Pair) == (int, str)
    assert type_args_given_to(_Below, _Pair) == (int, str)


def test_a_base_never_given_arguments_has_none() -> None:
    """A class that does not derive from it gives it nothing."""
    assert type_args_given_to(_Mixin, _Pair) == ()
