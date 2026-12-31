"""Tests for what the CLI tells the user about the errors its use cases raise.

Each handler prints what went wrong and what to do about it, then exits: with 2
when there is no user or workspace to work with, with 1 for any other error.
"""

import inspect
from pathlib import Path
from typing import Any

import jupiter.cli.command.exceptions as exceptions_module
import pytest
from jupiter.cli.command.exceptions import (
    BigPlanMilestoneAlreadyExistsForDateHandler,
    ContactAlreadyExistsHandler,
    EntityIsAlreadyActiveHandler,
    EntityIsAlreadyDraftHandler,
    InvalidLoginCredentialsHandler,
    InvalidLoginMethodHandler,
    JournalExistsForDatePeriodCombinationHandler,
    TagAlreadyExistsHandler,
    TimePlanExistsForDatePeriodCombinationHandler,
    UserAlreadyExistsHandler,
    UserNotAllowedAccessToEntityHandler,
    UserNotFoundHandler,
    WorkspaceAlreadyExistsHandler,
    WorkspaceNotFoundHandler,
)
from jupiter.cli.config import JupiterExceptionHandler
from jupiter.cli.testing.commands import cli_properties
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.framework.appform.appform import handled_exception_type
from rich.console import Console

# What the use case said, which some handlers pass on and others keep back.
_SAID = "what the use case said"
_DOCS = "For more information checkout: https://docs.example.com/init"

_Handler = type[JupiterExceptionHandler[Any]]  # type: ignore[misc]

# What each handler prints, line by line, and the code it exits with.
_TOLD: dict[_Handler, tuple[list[str], int]] = {
    UserAlreadyExistsHandler: (
        [
            "A user with the same identity already seems to exist here!",
            "Please try creating another user.",
        ],
        1,
    ),
    WorkspaceAlreadyExistsHandler: (
        [
            "A workspace already exists for this user!",
            "Each user can only have one workspace.",
        ],
        1,
    ),
    InvalidLoginCredentialsHandler: (
        [
            "The user and/or password are invalid!",
            "You can:",
            " * Run `login` to login.",
            " * Run 'init' to create a user and workspace!",
            " * Run 'reset-password' to reset your password!",
            _DOCS,
        ],
        1,
    ),
    InvalidLoginMethodHandler: (
        ["This account does not use local authentication.", _SAID],
        1,
    ),
    TimePlanExistsForDatePeriodCombinationHandler: (
        ["A time plan for that particular day and period already exists"],
        1,
    ),
    BigPlanMilestoneAlreadyExistsForDateHandler: (
        ["A big plan milestone for that particular date already exists"],
        1,
    ),
    JournalExistsForDatePeriodCombinationHandler: (
        ["A journal for that particular day and period already exists"],
        1,
    ),
    TagAlreadyExistsHandler: (["A tag for that particular name already exists"], 1),
    ContactAlreadyExistsHandler: (
        ["A contact for that particular name already exists"],
        1,
    ),
    EntityIsAlreadyActiveHandler: ([_SAID], 1),
    EntityIsAlreadyDraftHandler: ([_SAID], 1),
    UserNotFoundHandler: (
        [
            "The user you're trying to operate as doesn't seem to exist! "
            "Please run `init` to create a user and workspace.",
            _DOCS,
        ],
        2,
    ),
    WorkspaceNotFoundHandler: (
        [
            "The workspace you're trying to operate in doesn't seem to exist! "
            "Please run `init` to create a user and workspace.",
            _DOCS,
        ],
        2,
    ),
    UserNotAllowedAccessToEntityHandler: (
        ["You are not allowed to access this entity.", _SAID],
        1,
    ),
}


def _handlers_of_the_module() -> set[_Handler]:
    """The handlers the CLI takes from the module: those defined in it."""
    return {
        obj
        for obj in vars(exceptions_module).values()
        if inspect.isclass(obj)
        and issubclass(obj, JupiterExceptionHandler)
        and obj.__module__ == exceptions_module.__name__
    }


def test_every_handler_of_the_module_has_what_it_tells_here() -> None:
    """A new handler is not left untested."""
    assert _handlers_of_the_module() == set(_TOLD)


@pytest.mark.parametrize(
    "handler_type",
    [pytest.param(h, id=h.__name__) for h in sorted(_TOLD, key=lambda h: h.__name__)],
)
def test_an_error_is_explained_and_ends_the_command(
    handler_type: _Handler, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """What the user is told, and the code the CLI exits with."""
    lines, code = _TOLD[handler_type]
    handler = handler_type(
        make_global_properties(), cli_properties(tmp_path / "session.json")
    )

    with pytest.raises(SystemExit) as exited:
        handler.handle(Console(), handled_exception_type(handler_type)(_SAID))

    assert exited.value.code == code
    assert capsys.readouterr().out.splitlines() == lines
