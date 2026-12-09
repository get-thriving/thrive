"""Tests for what reaches Sentry (ADR 0025).

These run the real ``SentryTelemetry.prepare`` with a transport that keeps the
envelopes in memory, then provoke each kind of failure the services can have and
check whether Sentry would have heard about it. They are the executable form of
the capture contract in the ADR.

Tests marked ``xfail`` are the gaps the ADR lists. They are strict, so closing a
gap makes its test fail until the marker is removed.
"""

import logging
from collections.abc import Callable, Iterator
from typing import Any, Final, cast

import pytest
import sentry_sdk
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from jupiter.framework.appform.webapi.exception import (
    WebApiError,
    WebApiExceptionHandler,
)
from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.service_properties import ServiceProperties
from jupiter.framework.telemetry.sentry import sentry as sentry_module
from jupiter.framework.telemetry.sentry.sentry import SentryTelemetry
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport
from starlette import status
from starlette.testclient import TestClient

_DSN: Final[str] = "https://key@o0.ingest.sentry.io/0"
_LOGGER = logging.getLogger("jupiter.test.sentry")


class _MemoryTransport(Transport):
    """A transport that keeps the error events instead of sending them."""

    events: list[dict[str, Any]]  # type: ignore[explicit-any]

    def __init__(self) -> None:
        """Constructor."""
        super().__init__()
        self.events = []

    def capture_envelope(self, envelope: Envelope) -> None:
        """Keep the events in the envelope."""
        for item in envelope.items:
            if item.type == "event":
                self.events.append(cast(dict[str, Any], item.payload.json))  # type: ignore[explicit-any]

    def flush(
        self, timeout: float, callback: Callable[[int, float], None] | None = None
    ) -> None:
        """Nothing is buffered."""


class _BadGatewayError(Exception):
    """An upstream failure the API turns into a 502."""


class _ConflictError(Exception):
    """An expected business conflict the API turns into a 409."""


class _BadGatewayHandler(
    WebApiExceptionHandler[GlobalProperties, ServiceProperties, _BadGatewayError]
):
    """Turns an upstream failure into a 502, as the webapi's handlers do."""

    @staticmethod
    def get_status_code() -> int:
        """Get the status code for the exception."""
        return status.HTTP_502_BAD_GATEWAY

    def get_detail(self, exception: _BadGatewayError) -> WebApiError:
        """Get the detail for the exception."""
        return WebApiError.simple("Upstream failed", str(exception))


class _ConflictHandler(
    WebApiExceptionHandler[GlobalProperties, ServiceProperties, _ConflictError]
):
    """Turns an expected conflict into a 409, as the webapi's handlers do."""

    @staticmethod
    def get_status_code() -> int:
        """Get the status code for the exception."""
        return status.HTTP_409_CONFLICT

    def get_detail(self, exception: _ConflictError) -> WebApiError:
        """Get the detail for the exception."""
        return WebApiError.simple("Already exists", str(exception))


@pytest.fixture()
def transport(monkeypatch: pytest.MonkeyPatch) -> Iterator[_MemoryTransport]:
    """Run ``SentryTelemetry.prepare`` against an in-memory transport."""
    memory = _MemoryTransport()
    real_init = sentry_sdk.init

    def init_with_memory_transport(**kwargs: Any) -> Any:  # type: ignore[explicit-any]
        return real_init(**kwargs, transport=memory)

    monkeypatch.setattr(sentry_module.sentry_sdk, "init", init_with_memory_transport)

    root = logging.getLogger()
    saved_handlers, saved_level = list(root.handlers), root.level
    for handler in saved_handlers:
        root.removeHandler(handler)
    try:
        SentryTelemetry(_DSN).prepare()
        yield memory
    finally:
        sentry_sdk.get_client().close()
        for handler in list(root.handlers):
            root.removeHandler(handler)
        for handler in saved_handlers:
            root.addHandler(handler)
        root.setLevel(saved_level)


def _app() -> FastAPI:
    """A web app that fails in the ways the webapi does."""
    app = FastAPI()
    global_properties = cast(GlobalProperties, None)
    service_properties = cast(ServiceProperties, None)
    _BadGatewayHandler(
        global_properties, service_properties, _BadGatewayError
    ).attach_handler(app)
    _ConflictHandler(
        global_properties, service_properties, _ConflictError
    ).attach_handler(app)

    @app.get("/unhandled")
    async def unhandled() -> JSONResponse:
        raise RuntimeError("unhandled in route")

    @app.get("/bad-gateway")
    async def bad_gateway() -> JSONResponse:
        raise _BadGatewayError("upstream is down")

    @app.get("/conflict")
    async def conflict() -> JSONResponse:
        raise _ConflictError("already there")

    return app


def _messages(transport: _MemoryTransport) -> list[str]:
    """The message or exception type of each captured event."""
    result: list[str] = []
    for event in transport.events:
        exceptions = event.get("exception", {}).get("values", [])
        if exceptions:
            result.append(exceptions[-1]["type"])
        else:
            result.append(event.get("logentry", {}).get("message", ""))
    return result


def test_an_error_log_is_an_issue(transport: _MemoryTransport) -> None:
    """``LOGGER.error`` reaches Sentry, with or without an exception."""
    _LOGGER.error("something went wrong")

    assert _messages(transport) == ["something went wrong"]


def test_a_logged_exception_is_an_issue_with_its_stack(
    transport: _MemoryTransport,
) -> None:
    """``LOGGER.exception`` in a swallowing ``except`` block keeps its exception."""
    try:
        raise ValueError("item failed")
    except ValueError:
        _LOGGER.exception("could not process item")

    assert _messages(transport) == ["ValueError"]


def test_warnings_and_info_are_not_issues(transport: _MemoryTransport) -> None:
    """Below ERROR is context, never an issue. Anything we need to see must log ERROR."""
    _LOGGER.info("started")
    _LOGGER.warning("looks odd")

    assert transport.events == []


def test_an_unhandled_route_exception_is_an_issue(
    transport: _MemoryTransport,
) -> None:
    """A bug in a route is reported even though no handler or log mentions it."""
    client = TestClient(_app(), raise_server_exceptions=False)

    response = client.get("/unhandled")

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert _messages(transport) == ["RuntimeError"]


def test_an_expected_conflict_is_not_an_issue(transport: _MemoryTransport) -> None:
    """Expected business errors answered by a 4xx handler stay out of Sentry."""
    client = TestClient(_app(), raise_server_exceptions=False)

    response = client.get("/conflict")

    assert response.status_code == status.HTTP_409_CONFLICT
    assert transport.events == []


@pytest.mark.xfail(
    strict=True,
    reason="ADR 0025: a handler that answers 5xx hides the error from Sentry.",
)
def test_a_handled_server_error_is_an_issue(transport: _MemoryTransport) -> None:
    """A handler that answers 5xx says the server failed, so Sentry must hear of it."""
    client = TestClient(_app(), raise_server_exceptions=False)

    response = client.get("/bad-gateway")

    assert response.status_code == status.HTTP_502_BAD_GATEWAY
    assert _messages(transport) == ["_BadGatewayError"]


@pytest.mark.xfail(
    strict=True,
    reason="ADR 0025: SentryTelemetry accepts an empty DSN and then sends nothing.",
)
def test_sentry_without_a_dsn_is_refused() -> None:
    """Choosing the Sentry telemetry with no DSN must fail at start, not go quiet."""
    with pytest.raises(ValueError, match="DSN"):
        SentryTelemetry("").prepare()


@pytest.mark.xfail(
    strict=True,
    reason="ADR 0025: user content must not be sent by default.",
)
def test_personal_data_is_not_sent_by_default(transport: _MemoryTransport) -> None:
    """Thrive holds journals and plans, so the SDK must not attach user data itself."""
    assert sentry_sdk.get_client().options["send_default_pii"] is False
