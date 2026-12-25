"""Tests for finding the subclasses of a base that a module defines."""

import types
from collections.abc import Iterator
from typing import Generic, TypeVar

from jupiter.framework.utils.classes_defined_in import classes_defined_in

_T = TypeVar("_T")


class _Handler(Generic[_T]):
    """A base, generic in what it handles."""


class _Elsewhere(_Handler[int]):
    """A handler from another module."""


def _module() -> types.ModuleType:
    """A module that defines a base's subclasses, imports one, and holds other things."""
    module = types.ModuleType("_handlers")

    class Concrete(_Handler[str]):
        pass

    class StillGeneric(_Handler[_T], Generic[_T]):
        pass

    class Unrelated:
        pass

    for cls in (Concrete, StillGeneric, Unrelated):
        cls.__module__ = module.__name__
        setattr(module, cls.__name__, cls)
    module._Handler = _Handler  # type: ignore[attr-defined]
    module._Elsewhere = _Elsewhere  # type: ignore[attr-defined]
    module.a_number = 3  # type: ignore[attr-defined]
    return module


def test_the_concrete_subclasses_the_module_defines_are_found() -> None:
    """Not the base, not what is imported, not what is still generic."""
    found: Iterator[type[_Handler[object]]] = classes_defined_in(_module(), _Handler)

    assert [cls.__name__ for cls in found] == ["Concrete"]


def test_the_generic_ones_are_found_when_asked_for() -> None:
    found: Iterator[type[_Handler[object]]] = classes_defined_in(
        _module(), _Handler, generic=True
    )

    assert [cls.__name__ for cls in found] == ["StillGeneric"]


def test_a_base_that_is_not_generic_has_concrete_subclasses() -> None:
    """They have no type parameters at all."""
    module = types.ModuleType("_plain")

    class Base:
        pass

    class Plain(Base):
        pass

    Plain.__module__ = module.__name__
    module.Plain = Plain  # type: ignore[attr-defined]

    assert list(classes_defined_in(module, Base)) == [Plain]
    assert list(classes_defined_in(module, Base, generic=True)) == []
