"""Tests for the CLI's standard exception handlers."""

import io

import pytest
from jupiter.framework.appform.appform import handled_exception_type
from jupiter.framework.appform.cli import exceptions
from jupiter.framework.appform.cli.exception import CliExceptionHandler
from jupiter.framework.appform.cli.session_storage import SessionInfoNotFoundError
from jupiter.framework.auth.auth_token import (
    ExpiredAuthTokenError,
    InvalidAuthTokenError,
)
from jupiter.framework.component_properties import UnavailableForComponentError
from jupiter.framework.errors import InputValidationError, MultiInputValidationError
from jupiter.framework.global_properties import UnavailableGloballyError
from jupiter.framework.realm.realm import RealmDecodingError
from jupiter.framework.storage.connection import ConnectionPrepareError
from jupiter.framework.storage.repository import (
    EntityAlreadyExistsError,
    EntityNotFoundError,
)
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SampleServiceProperties,
)
from jupiter.framework.use_case import UnavailableForContextError
from rich.console import Console

_CASES = [
    (
        exceptions.UnavailableGloballyHandler,
        UnavailableGloballyError("closed"),
        1,
        "This action is not available\n",
    ),
    (
        exceptions.UnavailableForComponentHandler,
        UnavailableForComponentError("not here"),
        1,
        "This action is not available in component\n",
    ),
    (
        exceptions.UnavailableForContextHandler,
        UnavailableForContextError("not you"),
        1,
        "This action is not available in context\n",
    ),
    (
        exceptions.EntityNotFoundHandler,
        EntityNotFoundError("No book 3"),
        1,
        "No book 3\n",
    ),
    (
        exceptions.EntityAlreadyExistsHandler,
        EntityAlreadyExistsError("Book 3 exists"),
        1,
        "Book 3 exists\n",
    ),
    (
        exceptions.ExpiredAuthTokenHandler,
        ExpiredAuthTokenError("old"),
        1,
        "Your authentication token has expired.\nPlease log in again.\n",
    ),
    (
        exceptions.InvalidAuthTokenHandler,
        InvalidAuthTokenError("fake"),
        2,
        "Your session seems to be invalid! Please run 'init' or 'login' to fix this!\n",
    ),
    (
        exceptions.RealmDecodingHandler,
        RealmDecodingError("not a book"),
        1,
        "Could not decode the body\nnot a book\n",
    ),
    (
        exceptions.InputValidationHandler,
        InputValidationError("too long"),
        1,
        "Looks like there's something wrong with the command's arguments:\n"
        "  too long\n",
    ),
    (
        exceptions.MultiInputValidationHandler,
        MultiInputValidationError(
            {"name": InputValidationError("empty"), "isbn": InputValidationError("bad")}
        ),
        1,
        "Looks like there's something wrong with the command's arguments:\n"
        "  name: empty\n  isbn: bad\n",
    ),
    (
        exceptions.SessionInfoNotFoundHandler,
        SessionInfoNotFoundError("none"),
        1,
        "No session info found. Please log in or create a new account.\n",
    ),
]


@pytest.mark.parametrize(("handler_type", "exception", "code", "printed"), _CASES)
def test_each_standard_handler_says_what_happened_and_stops(
    handler_type: type[CliExceptionHandler],  # type: ignore[type-arg]
    exception: Exception,
    code: int,
    printed: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Each answers its exception with a message and an exit code."""
    console_output = io.StringIO()
    handler = handler_type(SampleGlobalProperties(), SampleServiceProperties())

    with pytest.raises(SystemExit) as stopped:
        handler.handle(Console(file=console_output), exception)

    assert handled_exception_type(handler_type) is type(exception)
    assert stopped.value.code == code
    assert capsys.readouterr().out + console_output.getvalue() == printed


def test_a_database_that_cannot_be_reached_says_so_and_stops(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """It points at the database's path."""
    handler = exceptions.ConnectionPrepareHandler(
        SampleGlobalProperties(), SampleServiceProperties()
    )

    with pytest.raises(SystemExit) as stopped:
        handler.handle(Console(), ConnectionPrepareError("no file"))

    assert handled_exception_type(exceptions.ConnectionPrepareHandler) is (
        ConnectionPrepareError
    )
    assert stopped.value.code == 2
    assert capsys.readouterr().out.startswith(
        "A connection to the database couldn't be established!\n"
        "Check if the database path exists\n"
    )


def test_every_standard_handler_is_tested() -> None:
    """A handler added to the module is added here too."""
    defined = {
        obj
        for obj in vars(exceptions).values()
        if isinstance(obj, type)
        and issubclass(obj, CliExceptionHandler)
        and obj.__module__ == exceptions.__name__
    }
    assert defined == {case[0] for case in _CASES} | {
        exceptions.ConnectionPrepareHandler
    }
