"""Tests for the errors the Web API answers with, and the base of its handlers."""

import logging
from typing import Final

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jupiter.framework.appform.webapi.exception import (
    WebApiError,
    WebApiErrorDetailItem,
    WebApiExceptionHandler,
)
from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.service_properties import ServiceProperties
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SampleServiceProperties,
)


class _ShelfError(Exception):
    """Something wrong with a shelf."""


class _AnsweringHandler(
    WebApiExceptionHandler[GlobalProperties, ServiceProperties, _ShelfError]
):
    """Answers with the status code it was given, and notes what it saw."""

    status_code: int = 400
    seen: list[_ShelfError]

    def __init__(self, status_code: int) -> None:
        super().__init__(
            SampleGlobalProperties(), SampleServiceProperties(), _ShelfError
        )
        self.seen = []
        _AnsweringHandler.status_code = status_code

    @staticmethod
    def get_status_code() -> int:
        return _AnsweringHandler.status_code

    def get_detail(self, exception: _ShelfError) -> WebApiError:
        return WebApiError.simple("Shelf trouble", str(exception))

    def on_exception(self, exc: _ShelfError) -> None:
        self.seen.append(exc)


_SHELF: Final[str] = "shelf 3"


def _client_of(handler: _AnsweringHandler) -> TestClient:
    app = FastAPI()
    handler.attach_handler(app)

    @app.get("/shelf")
    async def shelf() -> None:
        raise _ShelfError(_SHELF)

    return TestClient(app, raise_server_exceptions=False)


def test_a_simple_error_has_its_detail_as_a_string() -> None:
    """The reason, and what went wrong in a sentence."""
    assert WebApiError.simple("Not found", "No book 3").to_dict() == {
        "reason": "Not found",
        "detail": "No book 3",
    }


def test_a_validation_error_has_one_item_like_fastapis_own() -> None:
    """Where, what, and the kind of error, the way FastAPI reports bad input."""
    error = WebApiError.validation(
        "Bad input", loc=["body", "name"], msg="Too long", error_type="value_error"
    )

    assert error.to_dict() == {
        "reason": "Bad input",
        "detail": [{"loc": ["body", "name"], "msg": "Too long", "type": "value_error"}],
    }


def test_a_validations_error_has_an_item_per_problem() -> None:
    """Every field that is wrong, in order."""
    error = WebApiError.validations(
        "Bad input",
        [
            WebApiErrorDetailItem(loc=("body", "a"), msg="A", type="t"),
            WebApiErrorDetailItem(loc=("body", "b"), msg="B", type="t"),
        ],
    )

    assert error.to_dict()["detail"] == [
        {"loc": ["body", "a"], "msg": "A", "type": "t"},
        {"loc": ["body", "b"], "msg": "B", "type": "t"},
    ]


def test_an_attached_handler_answers_its_exception(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """With its status and detail, and a 4xx is expected so it logs nothing."""
    handler = _AnsweringHandler(409)

    with caplog.at_level(logging.WARNING):
        response = _client_of(handler).get("/shelf")

    assert response.status_code == 409
    assert response.json() == {"reason": "Shelf trouble", "detail": _SHELF}
    assert [str(e) for e in handler.seen] == [_SHELF]
    assert caplog.records == []


def test_a_handler_that_answers_5xx_logs_the_error_with_its_trace(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Answering swallows the exception, so it is logged for error tracking."""
    handler = _AnsweringHandler(503)

    with caplog.at_level(logging.ERROR):
        response = _client_of(handler).get("/shelf")

    assert response.status_code == 503
    [record] = caplog.records
    assert record.getMessage() == f"_ShelfError answered 503: {_SHELF}"
    assert record.exc_info is not None
    assert isinstance(record.exc_info[1], _ShelfError)
