"""Tests for the web api app form."""

import asyncio
import json
import logging
from typing import Final

import pytest
from jupiter.framework.appform.webapi.appform import WebApiAppForm
from jupiter.framework.base.trace_id import TRACE_ID_HEADER, TraceId
from jupiter.framework.telemetry.log_context import current_log_context
from starlette.requests import Request
from starlette.responses import Response

_LOGGER = logging.getLogger("jupiter.test.webapi_appform")
_TRACE: Final[str] = "aaaaaaaa-1c4e-4a5b-9d6f-0123456789ab"


def _request(trace_header: str | None) -> Request:
    headers = (
        []
        if trace_header is None
        else [(TRACE_ID_HEADER.lower().encode(), trace_header.encode())]
    )
    return Request({"type": "http", "headers": headers, "method": "GET", "path": "/"})


async def _logging_endpoint(request: Request) -> Response:
    """What the app does under the middleware: log, and say what it was logged under."""
    _ = request
    _LOGGER.info("handling")
    return Response(json.dumps(current_log_context()))


def test_the_log_context_middleware_binds_the_clients_trace_id(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Every request is logged under the trace id its client sent."""
    with caplog.at_level(logging.INFO, logger=_LOGGER.name):
        response = asyncio.run(
            WebApiAppForm._log_context_middleware(
                None,  # type: ignore[arg-type]
                _request(_TRACE),
                _logging_endpoint,  # type: ignore[arg-type]
            )
        )

    assert json.loads(response.body) == {"trace_id": _TRACE}
    assert [r.getMessage() for r in caplog.records] == ["handling"]
    assert current_log_context() == {}


def test_the_log_context_middleware_makes_one_up_when_there_is_none() -> None:
    """A request with no trace id gets a fresh, well formed one."""
    response = asyncio.run(
        WebApiAppForm._log_context_middleware(
            None,  # type: ignore[arg-type]
            _request(None),
            _logging_endpoint,  # type: ignore[arg-type]
        )
    )

    trace_id = json.loads(response.body)["trace_id"]
    assert TraceId.from_header_or_new(trace_id) == TraceId(trace_id)
