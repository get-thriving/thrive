"""No guest use case acts for a user it is told the id of.

A guest call needs no token, so a user id among its arguments is whatever the
caller says. Verifying an email address and creating a workspace once took one,
and then anyone could do them for anybody: try codes, make the workspace of a
user who had just signed up and take the recovery token of their password. The
steps after signing up go by the session sign up gave the user instead
(`LoadSessionUserService`).
"""

import dataclasses
import importlib
import inspect
import pkgutil
import typing
from collections.abc import Iterator

import jupiter.core
import pytest
from jupiter.core.config import JupiterGuestMutationUseCase, JupiterGuestReadonlyUseCase
from jupiter.framework.base.entity_id import EntityId


def _all_subclasses(cls: type) -> Iterator[type]:
    for sub in cls.__subclasses__():
        yield sub
        yield from _all_subclasses(sub)


def _guest_use_cases() -> list[type]:
    for module in pkgutil.walk_packages(jupiter.core.__path__, "jupiter.core."):
        importlib.import_module(module.name)
    return sorted(
        {
            cls
            for base in (JupiterGuestMutationUseCase, JupiterGuestReadonlyUseCase)
            for cls in _all_subclasses(base)
            if not inspect.isabstract(cls)
            and cls.__module__.startswith("jupiter.core.")
        },
        key=lambda cls: (cls.__module__, cls.__name__),
    )


def _user_ids_in(args_type: type) -> list[str]:
    hints = typing.get_type_hints(args_type)
    return [
        field.name
        for field in dataclasses.fields(args_type)
        if "user" in field.name
        and EntityId in (hints[field.name], *typing.get_args(hints[field.name]))
    ]


def test_there_are_guest_use_cases_to_check() -> None:
    """The walk finds them, signing up among them."""
    names = {cls.__name__ for cls in _guest_use_cases()}

    assert "InitCreateUserLocalUseCase" in names
    assert "InitCreateWorkspaceUseCase" in names


@pytest.mark.parametrize("use_case", _guest_use_cases(), ids=lambda cls: cls.__name__)
def test_no_guest_use_case_takes_a_user_id(use_case: type) -> None:
    """The user a guest call is for comes from its session."""
    args_type = typing.get_type_hints(use_case._execute)["args"]

    assert _user_ids_in(args_type) == []
