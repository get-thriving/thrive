"""The type arguments a class gives its generic bases."""

from typing import get_args, get_origin


def first_type_args(klass: type) -> tuple[object, ...]:
    """The type arguments of the first of the class's bases to have any.

    A class that names no generic base has the bases of the nearest class above it
    that does.
    """
    for base in getattr(klass, "__orig_bases__", ()):
        if args := get_args(base):
            return args
    return ()


def type_args_given_to(klass: type, origin: type) -> tuple[object, ...]:
    """The type arguments that the class, or one above it, gives `origin`."""
    for ancestor in klass.__mro__:
        for base in getattr(ancestor, "__orig_bases__", ()):
            if get_origin(base) is origin:
                return get_args(base)
    return ()
