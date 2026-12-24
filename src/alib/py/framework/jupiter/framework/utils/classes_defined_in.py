"""The subclasses of a base that a module defines."""

import types
from collections.abc import Callable, Iterator
from typing import TypeVar, cast

_T = TypeVar("_T")


def classes_defined_in(  # type: ignore[explicit-any]
    the_module: types.ModuleType,
    base: Callable[..., _T],
    *,
    generic: bool = False,
) -> Iterator[type[_T]]:
    """The subclasses of a base that a module defines, and does not import.

    Only the concrete ones, those that take no type parameters, unless `generic`
    asks for the ones that still do. The base itself is never one of them. It is
    taken as what makes a `_T`, as a type of an abstract class cannot be.
    """
    base_type = cast(type, base)
    for obj in list(the_module.__dict__.values()):
        if not isinstance(obj, type) or obj is base or not issubclass(obj, base_type):
            continue
        if obj.__module__ != the_module.__name__:
            continue
        if bool(getattr(obj, "__parameters__", ())) != generic:
            continue
        yield cast(type[_T], obj)
