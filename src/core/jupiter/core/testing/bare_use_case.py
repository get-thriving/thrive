"""A use case built without its constructor, for the older hand-built tests."""

from typing import Any, TypeVar

_UseCaseT = TypeVar("_UseCaseT")


def bare_use_case(cls: type[_UseCaseT], **attrs: Any) -> Any:  # type: ignore[explicit-any]
    """A ``cls`` with only the attributes in ``attrs``, and nothing else set up.

    New tests run use cases through the ``world`` fixture instead (ADR 0027).
    """
    the_use_case = object.__new__(cls)
    for key, value in attrs.items():
        setattr(the_use_case, key, value)
    return the_use_case
