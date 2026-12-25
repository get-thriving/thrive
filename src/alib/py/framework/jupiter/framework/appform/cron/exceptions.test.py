"""Tests for the cron app form's standard exception handlers."""

from json import JSONDecodeError

import pytest
from jupiter.framework.appform.appform import handled_exception_type
from jupiter.framework.appform.cron import exceptions
from jupiter.framework.appform.cron.exception import CronExceptionHandler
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
from jupiter.framework.use_case import UnavailableForContextError

_HANDLED = {
    exceptions.UnavailableGloballyHandler: UnavailableGloballyError,
    exceptions.UnavailableForComponentHandler: UnavailableForComponentError,
    exceptions.UnavailableForContextHandler: UnavailableForContextError,
    exceptions.EntityNotFoundHandler: EntityNotFoundError,
    exceptions.EntityAlreadyExistsHandler: EntityAlreadyExistsError,
    exceptions.ExpiredAuthTokenHandler: ExpiredAuthTokenError,
    exceptions.InvalidAuthTokenHandler: InvalidAuthTokenError,
    exceptions.RealmDecodingHandler: RealmDecodingError,
    exceptions.InputValidationHandler: InputValidationError,
    exceptions.MultiInputValidationHandler: MultiInputValidationError,
    exceptions.JSONDecodeHandler: JSONDecodeError,
}


@pytest.mark.parametrize(("handler", "exception"), list(_HANDLED.items()))
def test_each_standard_handler_answers_its_exception(
    handler: type[CronExceptionHandler],  # type: ignore[type-arg]
    exception: type[Exception],
) -> None:
    """Each is a cron handler, and the app form registers it for its exception."""
    assert issubclass(handler, CronExceptionHandler)
    assert handled_exception_type(handler) is exception


def test_every_standard_handler_is_tested() -> None:
    """A handler added to the module is added here too."""
    defined = {
        obj
        for obj in vars(exceptions).values()
        if isinstance(obj, type)
        and issubclass(obj, CronExceptionHandler)
        and obj.__module__ == exceptions.__name__
    }
    assert defined == set(_HANDLED)
