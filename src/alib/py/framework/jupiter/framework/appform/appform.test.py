"""Tests for what every app form shares: telling which handler answers an exception."""

from typing import Generic, TypeVar

import pytest
from jupiter.framework.appform.appform import handled_exception_type, handler_for
from jupiter.framework.appform.cron.exception import CronExceptionHandler
from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.service_properties import ServiceProperties
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.testing.sample_app.shelf_jammed_cron_handler import (
    ShelfJammedCronHandler,
)
from jupiter.framework.testing.sample_app.shelf_jammed_error import ShelfJammedError

_ExceptionT = TypeVar("_ExceptionT", bound=Exception)


class _AppHandler(
    CronExceptionHandler[GlobalProperties, ServiceProperties, _ExceptionT],
    Generic[_ExceptionT],
):
    """An app's own base for handlers, which takes just the exception."""


class _NotFoundHandler(_AppHandler[EntityNotFoundError]):
    """Handled through the app's base."""


class _BookNotFoundError(EntityNotFoundError):
    """A more particular not found."""


def test_the_exception_of_a_handler_on_the_frameworks_base_is_its_last_argument() -> (
    None
):
    """The framework's bases take the properties first, and the exception last."""
    assert handled_exception_type(ShelfJammedCronHandler) is ShelfJammedError


def test_the_exception_of_a_handler_on_an_apps_base_is_its_only_argument() -> None:
    """An app's base that takes just the exception works the same."""
    assert handled_exception_type(_NotFoundHandler) is EntityNotFoundError


def test_a_handler_of_no_exception_is_refused() -> None:
    """A handler whose base names no exception is a mistake, and said so."""

    class _Confused(_AppHandler):  # type: ignore[type-arg]
        """Its base is not given an exception."""

    with pytest.raises(Exception, match="Could not tell which exception _Confused"):
        handled_exception_type(_Confused)


def test_an_exception_is_answered_by_the_handler_of_its_class() -> None:
    """The handler of the very class comes first."""
    handlers: dict[type[Exception], str] = {
        EntityNotFoundError: "not found",
        _BookNotFoundError: "no book",
    }

    assert handler_for(handlers, _BookNotFoundError()) == "no book"


def test_an_exception_with_no_handler_of_its_own_goes_to_its_bases() -> None:
    """A more particular error is answered like the error it is a kind of."""
    handlers: dict[type[Exception], str] = {EntityNotFoundError: "not found"}

    assert handler_for(handlers, _BookNotFoundError()) == "not found"


def test_an_exception_nothing_answers_has_no_handler() -> None:
    """Nothing in its ancestry has a handler."""
    assert handler_for({EntityNotFoundError: "not found"}, ShelfJammedError()) is None
