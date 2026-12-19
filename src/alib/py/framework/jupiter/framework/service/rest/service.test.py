"""Tests for the rest service."""

import asyncio
import json
from typing import Final

from jupiter.framework.base.trace_id import TRACE_ID_HEADER, TraceId
from jupiter.framework.service.rest.service import RestService
from jupiter.framework.telemetry.log_context import current_log_context
from starlette.requests import Request
from starlette.responses import Response

_TRACE: Final[str] = "aaaaaaaa-1c4e-4a5b-9d6f-0123456789ab"


async def _endpoint(request: Request) -> Response:
    _ = request
    return Response(json.dumps(current_log_context()))


def test_the_trace_id_middleware_binds_it_and_hands_it_to_the_request() -> None:
    """The handler logs under the client's trace and can read it off the request."""
    request = Request(
        {
            "type": "http",
            "headers": [(TRACE_ID_HEADER.lower().encode(), _TRACE.encode())],
            "method": "GET",
            "path": "/",
        }
    )

    response = asyncio.run(
        RestService._trace_id_middleware(
            None,  # type: ignore[arg-type]
            request,
            _endpoint,  # type: ignore[arg-type]
        )
    )

    assert json.loads(response.body) == {"trace_id": _TRACE}
    assert request.state.trace_id == TraceId(_TRACE)
    assert current_log_context() == {}
