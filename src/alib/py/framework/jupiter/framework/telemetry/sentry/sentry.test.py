"""Tests for what reaches Sentry (ADR 0025).

These run the real ``SentryTelemetry.prepare`` with a transport that keeps the
envelopes in memory, then provoke each kind of failure the services can have and
check whether Sentry would have heard about it. They are the executable form of
the capture contract in the ADR.

Each gap the ADR listed has a test here, so none of them can open again.
"""

import asyncio
import logging
import signal
import subprocess
import sys
import textwrap
from collections.abc import Callable, Iterator
from typing import Any, Final, cast

import pytest
import sentry_sdk
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from jupiter.framework.appform.cron.appform import Cron
from jupiter.framework.appform.webapi.exception import (
    WebApiError,
    WebApiExceptionHandler,
)
from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.service_properties import ServiceProperties
from jupiter.framework.telemetry.sentry import sentry as sentry_module
from jupiter.framework.telemetry.sentry.sentry import SentryTelemetry, scrub_event
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport
from starlette import status
from starlette.testclient import TestClient

_DSN: Final[str] = "https://key@o0.ingest.sentry.io/0"
_LOGGER = logging.getLogger("jupiter.test.sentry")


def _telemetry(dsn: str | None = _DSN) -> SentryTelemetry:
    """A Sentry telemetry for a service called ``test-service``."""
    return SentryTelemetry(
        dsn,
        service="test-service",
        environment="staging",
        release="1.2.3",
        instance="Main",
    )


class _MemoryTransport(Transport):
    """A transport that keeps the error events instead of sending them."""

    events: list[dict[str, Any]]  # type: ignore[explicit-any]
    check_ins: list[dict[str, Any]]  # type: ignore[explicit-any]

    def __init__(self) -> None:
        """Constructor."""
        super().__init__()
        self.events = []
        self.check_ins = []

    def capture_envelope(self, envelope: Envelope) -> None:
        """Keep the events in the envelope."""
        for item in envelope.items:
            if item.type == "event":
                self.events.append(cast(dict[str, Any], item.payload.json))  # type: ignore[explicit-any]
            elif item.type == "check_in":
                self.check_ins.append(cast(dict[str, Any], item.payload.json))  # type: ignore[explicit-any]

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
    saved_sigterm = signal.getsignal(signal.SIGTERM)
    for handler in saved_handlers:
        root.removeHandler(handler)
    try:
        _telemetry().prepare()
        yield memory
    finally:
        sentry_sdk.get_client().close()
        for handler in list(root.handlers):
            root.removeHandler(handler)
        for handler in saved_handlers:
            root.addHandler(handler)
        root.setLevel(saved_level)
        signal.signal(signal.SIGTERM, saved_sigterm)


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


def test_a_handled_server_error_is_an_issue(transport: _MemoryTransport) -> None:
    """A handler that answers 5xx says the server failed, so Sentry must hear of it."""
    client = TestClient(_app(), raise_server_exceptions=False)

    response = client.get("/bad-gateway")

    assert response.status_code == status.HTTP_502_BAD_GATEWAY
    assert _messages(transport) == ["_BadGatewayError"]


@pytest.mark.parametrize("dsn", [None, "", "   "])
def test_sentry_without_a_dsn_is_refused(dsn: str | None) -> None:
    """Choosing the Sentry telemetry with no DSN must fail at start, not go quiet."""
    with pytest.raises(ValueError, match="SENTRY_DSN"):
        _telemetry(dsn).prepare()


def test_personal_data_is_not_sent_by_default(transport: _MemoryTransport) -> None:
    """Thrive holds journals and plans, so the SDK must not attach user data itself."""
    options = sentry_sdk.get_client().options

    assert options["send_default_pii"] is False
    assert options["max_request_body_size"] == "never"
    assert options["enable_logs"] is False


def test_events_say_where_they_came_from(transport: _MemoryTransport) -> None:
    """One DSN or many, an issue names its service, environment, release and instance."""
    _LOGGER.error("something went wrong")

    (event,) = transport.events
    assert event["environment"] == "staging"
    assert event["release"] == "1.2.3"
    assert event["server_name"] == "test-service"
    assert event["tags"]["service"] == "test-service"
    assert event["tags"]["instance"] == "Main"


def test_scrubbing_drops_request_content_and_credentials() -> None:
    """Nothing from a body, query string or cookie, and no credential header, is sent."""
    event = scrub_event(
        {
            "request": {
                "url": "https://app.test/journal",
                "data": {"text": "dear diary"},
                "cookies": {"session": "s3cr3t"},
                "query_string": "code=abc",
                "headers": {
                    "Authorization": "Bearer s3cr3t",
                    "Cookie": "session=s3cr3t",
                    "User-Agent": "tests",
                },
            }
        },
        {},
    )

    assert event is not None
    assert event["request"] == {
        "url": "https://app.test/journal",
        "headers": {"User-Agent": "tests"},
    }


def test_sigterm_ends_the_process_normally_so_the_queue_is_sent() -> None:
    """A SIGTERM-ed job runs its exit handlers, which is when the SDK sends what it holds."""
    script = textwrap.dedent(
        """
        import atexit, sys, time
        import sentry_sdk
        from sentry_sdk.transport import Transport
        from jupiter.framework.telemetry.sentry.sentry import SentryTelemetry

        class T(Transport):
            def capture_envelope(self, envelope): pass
            def flush(self, timeout, callback=None):
                print("flushed", flush=True)

        real_init = sentry_sdk.init
        import jupiter.framework.telemetry.sentry.sentry as m
        m.sentry_sdk.init = lambda **kw: real_init(**kw, transport=T())
        SentryTelemetry(
            "https://key@o0.ingest.sentry.io/0",
            service="s", environment="e", release="r", instance="i",
        ).prepare()
        print("ready", flush=True)
        time.sleep(30)
        """
    )
    with subprocess.Popen(
        [sys.executable, "-I", "-c", script],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    ) as process:
        assert process.stdout is not None
        assert process.stdout.readline().strip() == "ready"
        process.send_signal(signal.SIGTERM)
        output, _ = process.communicate(timeout=20)

    assert process.returncode == 128 + signal.SIGTERM
    assert "flushed" in output


class _FakeCommand:
    """A cron command that does what it is told."""

    def __init__(self, failure: Exception | None) -> None:
        """Constructor."""
        self._failure = failure

    async def execute(self) -> None:
        """Run, or fail."""
        if self._failure is not None:
            raise self._failure


class _SomeJobUseCase:
    """Stands in for a background use case."""

    @staticmethod
    def get_background_mutation_crontab() -> str:
        """Run at the top of every hour."""
        return "0 * * * *"


class _SwallowingHandler:
    """A cron exception handler that, like the real ones, only logs."""

    def handle(self, exception: Exception) -> None:
        """Swallow it."""


def _cron(failure: Exception | None, handled: bool) -> Cron:  # type: ignore[type-arg]
    """A cron whose job fails with ``failure``, answered by a handler or not."""
    cron = object.__new__(Cron)
    cron.__dict__.update(
        _use_case_type=type("SomeJobUseCase", (_SomeJobUseCase,), {}),
        _command=_FakeCommand(failure),
        _exception_handlers=(
            {type(failure): _SwallowingHandler()}
            if handled and failure is not None
            else {}
        ),
    )
    return cron


@pytest.mark.parametrize(
    ("failure", "handled", "status"),
    [
        (None, False, "ok"),
        (ValueError("handled"), True, "error"),
    ],
)
def test_a_cron_run_checks_in_with_how_it_went(
    transport: _MemoryTransport,
    failure: Exception | None,
    handled: bool,
    status: str,
) -> None:
    """A run checks in, and a failure the handlers answer still counts as failed."""
    asyncio.run(_cron(failure, handled)._execute_command())

    assert [c["status"] for c in transport.check_ins] == ["in_progress", status]
    assert {c["monitor_slug"] for c in transport.check_ins} == {"some-job"}


def test_an_unhandled_cron_failure_checks_in_as_failed_and_still_raises(
    transport: _MemoryTransport,
) -> None:
    """The check-in does not swallow what the handlers did not answer."""
    with pytest.raises(RuntimeError, match="boom"):
        asyncio.run(_cron(RuntimeError("boom"), handled=False)._execute_command())

    assert [c["status"] for c in transport.check_ins] == ["in_progress", "error"]
