"""Tests for the Web API's standard exception handlers."""

import logging
from json import JSONDecodeError

import pytest
from jupiter.framework.appform.appform import handled_exception_type
from jupiter.framework.appform.webapi import exceptions
from jupiter.framework.appform.webapi.exception import WebApiExceptionHandler
from jupiter.framework.auth.auth_token import (
    ExpiredAuthTokenError,
    InvalidAuthTokenError,
)
from jupiter.framework.component_properties import UnavailableForComponentError
from jupiter.framework.errors import InputValidationError, MultiInputValidationError
from jupiter.framework.global_properties import UnavailableGloballyError
from jupiter.framework.realm.realm import RealmDecodingError
from jupiter.framework.storage.repository import (
    EntityAlreadyExistsError,
    EntityNotFoundError,
)
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SampleServiceProperties,
)
from jupiter.framework.use_case import UnavailableForContextError

_CASES = [
    (
        exceptions.UnavailableGloballyHandler,
        UnavailableGloballyError("closed"),
        406,
        {"reason": "This action is not available globally", "detail": "closed"},
    ),
    (
        exceptions.UnavailableForComponentHandler,
        UnavailableForComponentError("not here"),
        406,
        {"reason": "This action is not available in component", "detail": "not here"},
    ),
    (
        exceptions.UnavailableForContextHandler,
        UnavailableForContextError("not you"),
        406,
        {"reason": "This action is not available in context", "detail": "not you"},
    ),
    (
        exceptions.EntityNotFoundHandler,
        EntityNotFoundError("no book"),
        404,
        {"reason": "Entity does not exist", "detail": "no book"},
    ),
    (
        exceptions.EntityAlreadyExistsHandler,
        EntityAlreadyExistsError("two books"),
        400,
        {"reason": "Entity already exists", "detail": "two books"},
    ),
    (
        exceptions.ExpiredAuthTokenHandler,
        ExpiredAuthTokenError("old"),
        401,
        {"reason": "Your session token seems to be busted", "detail": "old"},
    ),
    (
        exceptions.InvalidAuthTokenHandler,
        InvalidAuthTokenError("fake"),
        426,
        {"reason": "Your session token seems to be invalid", "detail": "fake"},
    ),
    (
        exceptions.RealmDecodingHandler,
        RealmDecodingError("not a book"),
        422,
        {
            "reason": "Could not decode JSON body",
            "detail": [
                {
                    "loc": ["body"],
                    "msg": "not a book",
                    "type": "value_error.realmdecodingerror",
                }
            ],
        },
    ),
    (
        exceptions.InputValidationHandler,
        InputValidationError("too long"),
        422,
        {
            "reason": "Looks like there's something wrong with the command's arguments",
            "detail": [
                {
                    "loc": ["body"],
                    "msg": "too long",
                    "type": "value_error.inputvalidationerror",
                }
            ],
        },
    ),
    (
        exceptions.MultiInputValidationHandler,
        MultiInputValidationError(
            {"name": InputValidationError("empty"), "isbn": InputValidationError("bad")}
        ),
        422,
        {
            "reason": "Looks like there's something wrong with the command's arguments",
            "detail": [
                {
                    "loc": ["body", "name"],
                    "msg": "empty",
                    "type": "value_error.inputvalidationerror",
                },
                {
                    "loc": ["body", "isbn"],
                    "msg": "bad",
                    "type": "value_error.inputvalidationerror",
                },
            ],
        },
    ),
    (
        exceptions.JSONDecodeHandler,
        JSONDecodeError("Expecting value", "", 0),
        422,
        {
            "reason": "Expected JSON body, but none was found",
            "detail": "Expecting value: line 1 column 1 (char 0)",
        },
    ),
]


@pytest.mark.parametrize(("handler_type", "exception", "status", "body"), _CASES)
def test_each_standard_handler_answers_its_exception(
    handler_type: type[WebApiExceptionHandler],  # type: ignore[type-arg]
    exception: Exception,
    status: int,
    body: dict[str, object],
) -> None:
    """Each answers its exception with its status and what went wrong."""
    handler = handler_type(
        SampleGlobalProperties(), SampleServiceProperties(), type(exception)
    )

    assert handled_exception_type(handler_type) is type(exception)
    assert handler.get_status_code() == status
    assert handler.get_detail(exception).to_dict() == body


def test_every_standard_handler_is_tested() -> None:
    """A handler added to the module is added here too."""
    defined = {
        obj
        for obj in vars(exceptions).values()
        if isinstance(obj, type)
        and issubclass(obj, WebApiExceptionHandler)
        and obj.__module__ == exceptions.__name__
    }
    assert defined == {case[0] for case in _CASES}


def test_not_found_is_logged_as_a_warning_with_where_it_came_from(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A 404 alone does not say which lookup failed, so the log does."""
    handler = exceptions.EntityNotFoundHandler(
        SampleGlobalProperties(), SampleServiceProperties(), EntityNotFoundError
    )
    error = EntityNotFoundError("no book 3")

    with caplog.at_level(logging.WARNING):
        handler.on_exception(error)

    [record] = caplog.records
    assert record.levelno == logging.WARNING
    assert record.getMessage() == "Entity not found (EntityNotFoundError): no book 3"
    assert record.exc_info is not None
