"""Tests for what reaches Sentry (ADR 0026).

These run the real ``SentryTelemetry.prepare`` with a transport that keeps the
envelopes in memory, then provoke each kind of failure the services can have and
check whether Sentry would have heard about it. They are the executable form of
the capture contract in the ADR.

Each gap the ADR listed has a test here, so none of them can open again.
"""

import asyncio
import logging
import signal
import subprocess  # nosec B404
import sys
import textwrap
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any, Final, cast
from unittest.mock import MagicMock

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
from jupiter.framework.telemetry.log_context import LogIdentity, bind_log_context
from jupiter.framework.telemetry.sentry import sentry as sentry_module
from jupiter.framework.telemetry.sentry.sentry import SentryTelemetry
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport
from starlette import status
from starlette.testclient import TestClient

_DSN: Final[str] = "https://key@o0.ingest.sentry.io/0"
_LOGGER = logging.getLogger("jupiter.test.sentry")


class _TestSentryTelemetry(SentryTelemetry[GlobalProperties]):
    """What a project could fill in, made up so that nothing here is any one project's."""

    def _release(self) -> str:
        return "1.2.3"

    def _environment(self) -> str:
        return "staging"

    def _tags(self) -> dict[str, str]:
        return {"region": "eu", "cluster": "main"}

    def _sensitive_headers(self) -> frozenset[str]:
        return frozenset({"X-Partner-Signature"})

    def _loggers_without_sentry_logs(self) -> tuple[str, ...]:
        return ("jupiter.test.chatty",)


def _telemetry(
    dsn: str | None = _DSN,
    long_running: bool = False,
    traces_sample_rate: float = 0.0,
) -> _TestSentryTelemetry:
    """A Sentry telemetry for a service called ``test-service``."""
    return _TestSentryTelemetry(
        MagicMock(spec=GlobalProperties),
        dsn,
        service="test-service",
        long_running=long_running,
        traces_sample_rate=traces_sample_rate,
        trace_propagation_targets=("backend.test",),
    )


class _MemoryTransport(Transport):
    """A transport that keeps the error events instead of sending them."""

    events: list[dict[str, Any]]  # type: ignore[explicit-any]
    check_ins: list[dict[str, Any]]  # type: ignore[explicit-any]
    logs: list[dict[str, Any]]  # type: ignore[explicit-any]
    transactions: list[dict[str, Any]]  # type: ignore[explicit-any]

    def __init__(self) -> None:
        """Constructor."""
        super().__init__()
        self.events = []
        self.check_ins = []
        self.logs = []
        self.transactions = []

    def capture_envelope(self, envelope: Envelope) -> None:
        """Keep the events in the envelope."""
        for item in envelope.items:
            if item.type == "event":
                self.events.append(cast(dict[str, Any], item.payload.json))  # type: ignore[explicit-any]
            elif item.type == "transaction":
                self.transactions.append(cast(dict[str, Any], item.payload.json))  # type: ignore[explicit-any]
            elif item.type == "check_in":
                self.check_ins.append(cast(dict[str, Any], item.payload.json))  # type: ignore[explicit-any]
            elif item.type == "log":
                payload = cast(dict[str, Any], item.payload.json)  # type: ignore[explicit-any]
                self.logs.extend(payload["items"])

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


@contextmanager
def _prepared(
    monkeypatch: pytest.MonkeyPatch,
    long_running: bool,
    traces_sample_rate: float = 0.0,
) -> Iterator[_MemoryTransport]:
    """Run ``SentryTelemetry.prepare`` against an in-memory transport."""
    memory = _MemoryTransport()
    real_init = sentry_sdk.init
    # What other tests in this process left on the scopes, such as the user a use
    # case ran for, is not this service's.
    for scope in (sentry_sdk.get_isolation_scope(), sentry_sdk.get_current_scope()):
        scope.clear()

    def init_with_memory_transport(**kwargs: Any) -> Any:  # type: ignore[explicit-any]
        return real_init(**kwargs, transport=memory)

    monkeypatch.setattr(sentry_sdk, "init", init_with_memory_transport)

    root = logging.getLogger()
    saved_handlers, saved_level = list(root.handlers), root.level
    saved_sigterm = signal.getsignal(signal.SIGTERM)
    for handler in saved_handlers:
        root.removeHandler(handler)
    telemetry = _telemetry(
        long_running=long_running, traces_sample_rate=traces_sample_rate
    )
    try:
        telemetry.prepare()
        yield memory
    finally:
        telemetry.stop_heartbeat()
        sentry_sdk.get_client().close()
        for handler in list(root.handlers):
            root.removeHandler(handler)
        for handler in saved_handlers:
            root.addHandler(handler)
        root.setLevel(saved_level)
        signal.signal(signal.SIGTERM, saved_sigterm)


@pytest.fixture()
def transport(monkeypatch: pytest.MonkeyPatch) -> Iterator[_MemoryTransport]:
    """A service that runs and stops, such as a cron job."""
    with _prepared(monkeypatch, long_running=False) as memory:
        yield memory


@pytest.fixture()
def long_running_transport(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[_MemoryTransport]:
    """A service that serves until it is stopped, such as the web API."""
    monkeypatch.setattr(sentry_module, "_HEARTBEAT_SECONDS", 0.05)
    with _prepared(monkeypatch, long_running=True) as memory:
        yield memory


@pytest.fixture()
def traced_transport(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[_MemoryTransport]:
    """A web service that traces every request it gets."""
    monkeypatch.setattr(sentry_module, "_HEARTBEAT_SECONDS", 0.05)
    with _prepared(monkeypatch, long_running=True, traces_sample_rate=1.0) as memory:
        yield memory


@pytest.fixture()
def untraced_job_transport(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[_MemoryTransport]:
    """A job that was asked to trace everything."""
    with _prepared(monkeypatch, long_running=False, traces_sample_rate=1.0) as memory:
        yield memory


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
    """People keep journals and plans in the program, so the SDK must not attach user data itself."""
    options = sentry_sdk.get_client().options

    assert options["send_default_pii"] is False
    assert options["max_request_body_size"] == "never"
    assert options["enable_logs"] is True


def test_events_say_where_they_came_from(transport: _MemoryTransport) -> None:
    """One DSN or many, an issue names its service, environment, release and the project's tags."""
    _LOGGER.error("something went wrong")

    (event,) = transport.events
    assert event["environment"] == "staging"
    assert event["release"] == "1.2.3"
    assert event["server_name"] == "test-service"
    assert event["tags"]["service"] == "test-service"
    assert event["tags"]["region"] == "eu"
    assert event["tags"]["cluster"] == "main"


def test_scrubbing_drops_request_content_and_credentials() -> None:
    """Nothing from a body, query string or cookie, and no credential header, is sent."""
    event = _telemetry()._scrub_event(
        {
            "request": {
                "url": "https://app.test/journal",
                "data": {"text": "dear diary"},
                "cookies": {"session": "s3cr3t"},
                "query_string": "code=abc",
                "headers": {
                    "Authorization": "Bearer s3cr3t",
                    "Cookie": "session=s3cr3t",
                    "X-Api-Key": "k3y",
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


def test_the_project_adds_headers_that_never_leave_the_process() -> None:
    """A partner's signature is a credential the framework cannot know of."""
    event = _telemetry()._scrub_event(
        {
            "request": {
                "headers": {"X-Partner-Signature": "t=1,v1=abc", "Accept": "*/*"}
            }
        },
        {},
    )

    assert event is not None
    assert event["request"]["headers"] == {"Accept": "*/*"}


def _flushed_logs(transport: _MemoryTransport) -> list[dict[str, Any]]:  # type: ignore[explicit-any]
    """The log lines sent so far, once the SDK has been made to send what it holds."""
    sentry_sdk.get_client().flush()
    return transport.logs


def _attributes(log: dict[str, Any]) -> dict[str, Any]:  # type: ignore[explicit-any]
    """The attributes of a sent log line, as plain values."""
    return {name: value["value"] for name, value in log["attributes"].items()}


def test_the_log_lines_of_the_programs_code_reach_sentry_logs(
    transport: _MemoryTransport,
) -> None:
    """INFO and above, from the program's loggers, is searchable in Sentry next to its issues."""
    _LOGGER.info("started the thing")
    _LOGGER.warning("looks odd")

    logs = _flushed_logs(transport)

    assert [(log["level"], log["body"]) for log in logs] == [
        ("info", "started the thing"),
        ("warn", "looks odd"),
    ]
    attributes = _attributes(logs[0])
    assert attributes["service"] == "test-service"
    assert attributes["region"] == "eu"
    assert attributes["cluster"] == "main"
    assert attributes["logger.name"] == "jupiter.test.sentry"


def test_the_log_lines_of_libraries_do_not_reach_sentry_logs(
    transport: _MemoryTransport,
) -> None:
    """Their lines hold what the program does not control: query strings, URLs with keys."""
    logging.getLogger("uvicorn.access").info('GET /oauth?code=abc HTTP/1.1" 200')
    logging.getLogger("httpx").info("HTTP Request: GET https://maps.test/?key=abc")

    assert _flushed_logs(transport) == []


@pytest.mark.parametrize(
    "logger_name",
    [
        "jupiter.framework.progress_reporter.reporters.logging",
        # The project's, from its subclass.
        "jupiter.test.chatty.mailer",
    ],
)
def test_the_loggers_that_print_content_do_not_reach_sentry_logs(
    transport: _MemoryTransport, logger_name: str
) -> None:
    """Entity titles, and what the project's loggers print of what people typed, stay out."""
    logging.getLogger(logger_name).info("[created] Inbox task 12 buy milk")

    assert _flushed_logs(transport) == []


def test_the_trail_to_an_error_keeps_to_the_same_rules(
    transport: _MemoryTransport,
) -> None:
    """No library or content logger's line, and of a request only where it went."""
    sentry_sdk.get_isolation_scope().clear_breadcrumbs()
    _LOGGER.info("started the thing")
    logging.getLogger("httpx").info("HTTP Request: PATCH https://crm.test/c/a@b.test")
    logging.getLogger("jupiter.test.chatty.mailer").warning("failed for a@b.test")
    sentry_sdk.add_breadcrumb(
        type="http",
        category="httplib",
        data={
            "url": "https://crm.test/contacts/a@b.test?key=abc",
            "http.query": "key=abc",
            "http.method": "PATCH",
            "http.response.status_code": 422,
        },
    )

    _LOGGER.error("it broke")

    (event,) = transport.events
    crumbs = event["breadcrumbs"]["values"]
    assert [crumb["category"] for crumb in crumbs] == ["jupiter.test.sentry", "httplib"]
    assert crumbs[1]["data"] == {
        "url": "https://crm.test",
        "http.method": "PATCH",
        "http.response.status_code": 422,
    }


def test_an_error_does_not_hold_the_local_variables(
    transport: _MemoryTransport,
) -> None:
    """They are whatever the code was working on, such as a user and their address."""
    address = "@".join(["a", "b.test"])
    try:
        raise RuntimeError("it broke")
    except RuntimeError:
        _LOGGER.exception("it broke")

    (event,) = transport.events
    assert address not in str(event)
    frames = event["exception"]["values"][0]["stacktrace"]["frames"]
    assert not [frame for frame in frames if "vars" in frame]


def test_log_lines_keep_their_template_and_not_their_arguments(
    transport: _MemoryTransport,
) -> None:
    """The message has the values in it already; repeated as attributes they are only a second copy."""
    _LOGGER.info("synced %s items for %s", 3, "someone")

    (log,) = _flushed_logs(transport)

    attributes = _attributes(log)
    assert log["body"] == "synced 3 items for someone"
    assert attributes["sentry.message.template"] == "synced %s items for %s"
    assert not [name for name in attributes if "parameter" in name]


def test_log_lines_say_which_trace_use_case_and_user_they_were_written_under(
    transport: _MemoryTransport,
) -> None:
    """One query by trace, user or the user's tags finds the lines, and the issue they led to."""
    with sentry_sdk.isolation_scope():
        with bind_log_context(
            trace_id="t1",
            mutation_id="m1",
            use_case="DoTheThing",
            identity=LogIdentity(user_id="7", tags={"tenant_id": "9"}),
        ):
            _LOGGER.info("inside")
        _LOGGER.info("outside")

    inside, outside = _flushed_logs(transport)

    attributes = _attributes(inside)
    assert attributes["trace_id"] == "t1"
    assert attributes["mutation_id"] == "m1"
    assert attributes["use_case"] == "DoTheThing"
    assert attributes["user.id"] == "7"
    assert attributes["tenant_id"] == "9"
    assert not {"trace_id", "user.id", "tenant_id"} & set(_attributes(outside))


def test_an_error_says_which_user_it_hit_with_its_tags(
    transport: _MemoryTransport,
) -> None:
    """The user is the id alone, which is what counts the people a failure reaches."""
    with sentry_sdk.isolation_scope():
        with bind_log_context(
            identity=LogIdentity(user_id="7", tags={"tenant_id": "9"})
        ):
            _LOGGER.error("something went wrong")

    (event,) = transport.events
    assert event["user"] == {"id": "7"}
    assert event["tags"]["tenant_id"] == "9"


def test_an_error_says_which_use_case_it_happened_in(
    transport: _MemoryTransport,
) -> None:
    """So that the issues of one use case are found, and counted, by its name."""
    with sentry_sdk.isolation_scope():
        with bind_log_context(trace_id="t1", use_case="DoTheThing"):
            _LOGGER.error("something went wrong")

    (event,) = transport.events
    assert event["tags"]["use_case"] == "DoTheThing"


def test_an_error_with_no_user_names_none(transport: _MemoryTransport) -> None:
    """Jobs, guests and the system are not users, and must not look like the most affected one."""
    with sentry_sdk.isolation_scope():
        with bind_log_context(trace_id="t1"):
            _LOGGER.error("a job failed")

    (event,) = transport.events
    assert "user" not in event, event.get("user")
    assert "tenant_id" not in event["tags"]


def test_the_scrubber_keeps_the_user_id_and_nothing_else_about_the_user() -> None:
    """Whatever put an email, a name or an address on the user, only the id leaves."""
    event = _telemetry()._scrub_event(
        {
            "user": {
                "id": 7,
                "email": "someone@example.com",
                "username": "someone",
                "ip_address": "203.0.113.9",
            }
        },
        {},
    )

    assert event is not None
    assert event["user"] == {"id": "7"}


def test_the_scrubber_drops_a_user_without_an_id() -> None:
    """An address alone says who it was without saying anything useful."""
    event = _telemetry()._scrub_event({"user": {"ip_address": "203.0.113.9"}}, {})

    assert event is not None
    assert "user" not in event


def test_sigterm_ends_the_process_normally_so_the_queue_is_sent() -> None:
    """A SIGTERM-ed job runs its exit handlers, which is when the SDK sends what it holds."""
    script = textwrap.dedent(
        """
        import atexit, sys, time
        import sentry_sdk
        from sentry_sdk.transport import Transport
        from jupiter.framework.telemetry.sentry.sentry import SentryTelemetry

        class S(SentryTelemetry):
            def _release(self): return "r"
            def _environment(self): return "e"
            def _tags(self): return {}

        class T(Transport):
            def capture_envelope(self, envelope): pass
            def flush(self, timeout, callback=None):
                print("flushed", flush=True)

        real_init = sentry_sdk.init
        import jupiter.framework.telemetry.sentry.sentry as m
        m.sentry_sdk.init = lambda **kw: real_init(**kw, transport=T())
        S(None, "https://key@o0.ingest.sentry.io/0", service="s").prepare()
        print("ready", flush=True)
        time.sleep(30)
        """
    )
    with subprocess.Popen(  # nosec B603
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


def test_a_cron_run_may_start_late_and_run_long_before_it_is_reported(
    transport: _MemoryTransport,
) -> None:
    """Render starts a job near its time, so the monitor must allow for that."""
    asyncio.run(_cron(None, handled=False)._execute_command())

    config = transport.check_ins[0]["monitor_config"]
    assert config["schedule"]["type"] == "crontab"
    assert config["checkin_margin"] >= 10
    assert config["max_runtime"] >= 60


def test_a_long_running_service_sends_a_canary_when_it_starts(
    long_running_transport: _MemoryTransport,
) -> None:
    """It shows that a deploy's events reach the service's own project."""
    (canary,) = [
        e for e in long_running_transport.events if e.get("tags", {}).get("canary")
    ]

    assert canary["message"] == "canary: test-service 1.2.3 started"
    assert canary["level"] == "info"
    assert canary["fingerprint"] == ["canary", "test-service"]
    assert canary["release"] == "1.2.3"
    assert canary["tags"]["service"] == "test-service"


def test_a_canary_is_not_a_failure_and_does_not_leak_its_tag(
    long_running_transport: _MemoryTransport,
) -> None:
    """Later events are not canaries, and the canary does not look like an error."""
    logging.getLogger("jupiter.test.sentry").error("a real failure")

    real = [
        e for e in long_running_transport.events if not e.get("tags", {}).get("canary")
    ]
    assert [e["logentry"]["message"] for e in real] == ["a real failure"]


def test_a_job_that_runs_and_stops_sends_no_canary(
    transport: _MemoryTransport,
) -> None:
    """A cron job would send one a run, for nothing: its check-ins are its proof."""
    assert transport.events == []


def test_a_long_running_service_checks_in_and_keeps_checking_in(
    long_running_transport: _MemoryTransport,
) -> None:
    """Sentry reports it when the check-ins stop."""
    deadline = time.monotonic() + 5
    while len(long_running_transport.check_ins) < 3 and time.monotonic() < deadline:
        time.sleep(0.02)

    check_ins = long_running_transport.check_ins
    assert len(check_ins) >= 3
    assert {c["monitor_slug"] for c in check_ins} == {"heartbeat-test-service"}
    assert {c["status"] for c in check_ins} == {"ok"}
    assert check_ins[0]["monitor_config"]["schedule"]["type"] == "interval"
    assert check_ins[0]["monitor_config"]["checkin_margin"] >= 1


def test_the_heartbeat_stops_when_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    """So that a test, or a shutdown, does not leave a thread sending."""
    monkeypatch.setattr(sentry_module, "_HEARTBEAT_SECONDS", 0.05)

    with _prepared(monkeypatch, long_running=True):
        assert _heartbeat_threads()

    deadline = time.monotonic() + 5
    while _heartbeat_threads() and time.monotonic() < deadline:
        time.sleep(0.02)
    assert not _heartbeat_threads()


def _heartbeat_threads() -> list[threading.Thread]:
    return [t for t in threading.enumerate() if t.name == "sentry-heartbeat"]


def _traced_app() -> FastAPI:
    app = FastAPI()

    @app.get("/healthz")
    async def healthz() -> JSONResponse:
        return JSONResponse({"ok": True})

    @app.get("/page")
    async def page() -> JSONResponse:
        return JSONResponse({"ok": True})

    return app


def test_a_service_traces_the_requests_it_serves_and_scrubs_them(
    traced_transport: _MemoryTransport,
) -> None:
    """A slow request is followed from its trace, which holds no query string."""
    with TestClient(_traced_app()) as client:
        client.get("/page?code=SECRET&q=dear+diary")
    sentry_sdk.flush()

    assert [t["transaction"] for t in traced_transport.transactions] == ["/page"]
    transaction = traced_transport.transactions[0]
    assert "SECRET" not in str(transaction)
    assert "diary" not in str(transaction)
    assert transaction["request"]["url"].endswith("/page")
    assert transaction["tags"]["service"] == "test-service"


def test_a_health_check_is_not_traced(traced_transport: _MemoryTransport) -> None:
    """The platform and the uptime monitors ask all day; that is not a trace."""
    with TestClient(_traced_app()) as client:
        for _ in range(5):
            client.get("/healthz")
    sentry_sdk.flush()

    assert traced_transport.transactions == []


def test_a_job_does_not_trace(untraced_job_transport: _MemoryTransport) -> None:
    """Its check-ins say how long a run took, so there is nothing to follow."""
    with TestClient(_traced_app()) as client:
        client.get("/page")
    sentry_sdk.flush()

    assert untraced_job_transport.transactions == []


@pytest.mark.parametrize("rate", [-0.1, 1.5, float("nan"), float("inf")])
def test_a_trace_rate_that_is_not_a_share_stops_the_start(rate: float) -> None:
    """Rather than send too much, or nothing, without anyone knowing."""
    with pytest.raises(ValueError, match="from 0 to 1"):
        _telemetry(long_running=True, traces_sample_rate=rate)


def test_a_service_that_is_given_no_rate_begins_no_trace() -> None:
    """How much to trace is the deployment's to say, not the framework's."""
    assert _telemetry(long_running=True)._sample_trace({}) == 0.0


def test_traces_are_passed_to_the_hosts_the_project_names_and_no_one_else(
    traced_transport: _MemoryTransport,
) -> None:
    """Left alone the SDK tells every host it calls our trace ids and the release."""
    _ = traced_transport
    assert sentry_sdk.get_client().options["trace_propagation_targets"] == [
        "backend.test"
    ]


def test_the_sampler_takes_a_share_and_never_a_health_check() -> None:
    """A trace begun elsewhere keeps the decision made there."""
    sampler = _telemetry(long_running=True, traces_sample_rate=0.25)._sample_trace

    assert sampler({"asgi_scope": {"path": "/page"}}) == 0.25
    assert sampler({"asgi_scope": {"path": "/healthz"}}) == 0.0
    assert sampler({"asgi_scope": {"path": "/healthz"}, "parent_sampled": True}) == 0.0
    assert sampler({"asgi_scope": {"path": "/page"}, "parent_sampled": True}) == 1.0
    assert sampler({"asgi_scope": {"path": "/page"}, "parent_sampled": False}) == 0.0
    assert sampler({}) == 0.25


def test_the_scrubber_takes_query_strings_out_of_a_trace() -> None:
    """The URLs of outgoing requests carry keys and codes."""
    event = cast(
        Any,  # type: ignore[explicit-any]
        {
            "type": "transaction",
            "transaction": "/page",
            "user": {"id": 7, "email": "a@b.c"},
            "request": {
                "url": "https://app.test/page?code=SECRET",
                "query_string": "code=SECRET",
                "cookies": {"a": "b"},
            },
            "contexts": {
                "trace": {"data": {"http.query": "code=SECRET", "url.full": "x?y=1"}}
            },
            "spans": [
                {
                    "op": "http.client",
                    "description": "GET https://api.test/v1/send?key=SECRET",
                    "data": {
                        "url": "https://api.test/v1/send?key=SECRET",
                        "http.query": "key=SECRET",
                        "http.method": "GET",
                    },
                },
                {
                    "op": "db",
                    "description": "SELECT name FROM t WHERE id = ?",
                    "data": {"db.system": "sqlite"},
                },
            ],
        },
    )

    scrubbed = _telemetry()._scrub_transaction(event, {})

    assert scrubbed is not None
    assert "SECRET" not in str(scrubbed)
    assert scrubbed["user"] == {"id": "7"}
    assert scrubbed["request"] == {"url": "https://app.test/page"}
    http_span, db_span = cast(list[dict[str, object]], scrubbed["spans"])
    assert http_span["description"] == "GET https://api.test/v1/send"
    assert http_span["data"] == {
        "url": "https://api.test/v1/send",
        "http.method": "GET",
    }
    assert db_span["description"] == "SELECT name FROM t WHERE id = ?"


def test_a_trace_whose_request_has_no_url_keeps_what_is_left() -> None:
    """A websocket's or a background job's request may say no URL."""
    scrubbed = _telemetry()._scrub_transaction(
        cast(Any, {"type": "transaction", "request": {"method": "GET"}}),  # type: ignore[explicit-any]
        {},
    )

    assert scrubbed is not None
    assert scrubbed["request"] == {"method": "GET"}


class _PlainSentryTelemetry(SentryTelemetry[GlobalProperties]):
    """A project that adds nothing to what the framework keeps out."""

    def _release(self) -> str:
        return "1.2.3"

    def _environment(self) -> str:
        return "staging"

    def _tags(self) -> dict[str, str]:
        return {}


def test_a_project_adds_no_headers_or_loggers_unless_it_says_so() -> None:
    """The framework's own lists are kept as they are."""
    plain = _PlainSentryTelemetry(
        MagicMock(spec=GlobalProperties),
        _DSN,
        service="test-service",
        long_running=False,
        traces_sample_rate=0.0,
        trace_propagation_targets=(),
    )

    assert plain._sensitive_headers() == frozenset()
    assert plain._loggers_without_sentry_logs() == ()


def test_a_failed_check_in_is_warned_about_and_the_heartbeat_goes_on(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """A service is not taken down by Sentry being away."""
    telemetry = _telemetry(long_running=True)
    calls: list[int] = []

    def _check_in() -> None:
        calls.append(len(calls))
        if len(calls) > 1:
            raise RuntimeError("Sentry is away")

    monkeypatch.setattr(sentry_module, "_HEARTBEAT_SECONDS", 0.01)
    monkeypatch.setattr(telemetry, "_check_in", _check_in)

    try:
        with caplog.at_level(logging.WARNING, logger=sentry_module.__name__):
            telemetry._start_heartbeat()
            deadline = time.monotonic() + 5
            while len(calls) < 3 and time.monotonic() < deadline:
                time.sleep(0.01)
    finally:
        telemetry.stop_heartbeat()

    assert len(calls) >= 3
    assert "Could not check in to Sentry" in caplog.text


def test_span_data_that_is_no_mapping_is_left_alone() -> None:
    """Only a mapping can hold a URL to take the query string from."""
    scrubbed = _telemetry()._scrub_transaction(
        {"type": "transaction", "spans": [{"op": "task", "data": None}]}, {}
    )

    assert scrubbed is not None
    assert scrubbed["spans"] == [{"op": "task", "data": None}]


def test_a_url_that_cannot_be_read_has_no_origin() -> None:
    """Rather than the whole of it."""
    assert SentryTelemetry._origin("http://[::1") == ""


def test_sigterm_is_left_alone_off_the_main_thread_and_when_taken(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Only the main thread can set a handler, and one already set is kept."""

    def _owned(signum: int, frame: object) -> None:
        pass

    saved = signal.getsignal(signal.SIGTERM)
    try:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        thread = threading.Thread(target=SentryTelemetry._exit_normally_on_sigterm)
        thread.start()
        thread.join()
        assert signal.getsignal(signal.SIGTERM) is signal.SIG_DFL

        signal.signal(signal.SIGTERM, _owned)
        SentryTelemetry._exit_normally_on_sigterm()
        assert signal.getsignal(signal.SIGTERM) is _owned

        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        SentryTelemetry._exit_normally_on_sigterm()
        handler = signal.getsignal(signal.SIGTERM)
        assert callable(handler)
        with pytest.raises(SystemExit) as exited:
            handler(signal.SIGTERM, None)
        assert exited.value.code == 128 + signal.SIGTERM
    finally:
        signal.signal(signal.SIGTERM, saved)
