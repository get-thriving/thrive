"""Tests for the structured logs and what binds their context (ADR 0026)."""

import asyncio
import json
import logging
from collections.abc import Iterator
from typing import Any, Final

import pytest
import sentry_sdk
from jupiter.framework.appform.webapi.appform import WebApiAppForm
from jupiter.framework.base.trace_id import TRACE_ID_HEADER, TraceId
from jupiter.framework.service.rest.service import RestService
from jupiter.framework.telemetry.json_logging import (
    JsonFormatter,
    prepare_json_logging,
)
from jupiter.framework.telemetry.log_context import (
    bind_log_context,
    current_log_context,
)
from starlette.requests import Request
from starlette.responses import Response

_LOGGER = logging.getLogger("jupiter.test.json_logging")
_TRACE: Final[str] = "7f8d3b2a-1c4e-4a5b-9d6f-0123456789ab"
_OTHER_TRACE: Final[str] = "aaaaaaaa-1c4e-4a5b-9d6f-0123456789ab"


@pytest.fixture(autouse=True)
def _restore_logging() -> Iterator[None]:
    """Leave the root logger as it was found."""
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    yield
    root.handlers[:] = handlers
    root.setLevel(level)


def _lines(capsys: pytest.CaptureFixture[str]) -> list[dict[str, Any]]:  # type: ignore[explicit-any]
    """The records written so far, parsed; each must be one line of JSON."""
    out = capsys.readouterr().out
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def _prepare() -> None:
    prepare_json_logging(
        fields={
            "service": "test-service",
            "environment": "staging",
            "region": "eu",
            "version": "1.2.3",
        }
    )


def test_a_record_is_one_json_line_with_what_a_search_goes_by(
    capsys: pytest.CaptureFixture[str],
) -> None:
    _prepare()

    _LOGGER.warning("Disk at %d percent", 91)

    (record,) = _lines(capsys)
    assert record["level"] == "WARNING"
    assert record["logger"] == "jupiter.test.json_logging"
    assert record["message"] == "Disk at 91 percent"
    assert record["service"] == "test-service"
    assert record["environment"] == "staging"
    assert record["region"] == "eu"
    assert record["version"] == "1.2.3"
    assert record["timestamp"].endswith("+00:00")
    for field in ("trace_id", "mutation_id", "use_case"):
        assert field not in record


def test_info_gets_through_and_debug_does_not(
    capsys: pytest.CaptureFixture[str],
) -> None:
    _prepare()

    _LOGGER.debug("noise")
    _LOGGER.info("signal")

    assert [r["message"] for r in _lines(capsys)] == ["signal"]


def test_a_traceback_stays_on_the_line_of_its_record(
    capsys: pytest.CaptureFixture[str],
) -> None:
    _prepare()

    try:
        raise ValueError("boom")
    except ValueError:
        _LOGGER.exception("It failed")

    out = capsys.readouterr().out
    assert len(out.strip().splitlines()) == 1
    record = json.loads(out)
    assert "Traceback" in record["exception"]
    assert "ValueError: boom" in record["exception"]


def test_what_cannot_be_encoded_is_still_logged(
    capsys: pytest.CaptureFixture[str],
) -> None:
    _prepare()

    _LOGGER.info("Got %s", object)

    assert _lines(capsys)[0]["message"].startswith("Got <class")


def test_records_carry_the_context_they_are_logged_under(
    capsys: pytest.CaptureFixture[str],
) -> None:
    _prepare()

    with bind_log_context(trace_id=_TRACE):
        with bind_log_context(mutation_id="m-1", use_case="CreateThing"):
            _LOGGER.info("inside")
        _LOGGER.info("between")
    _LOGGER.info("outside")

    inside, between, outside = _lines(capsys)
    assert inside["trace_id"] == _TRACE
    assert inside["mutation_id"] == "m-1"
    assert inside["use_case"] == "CreateThing"
    assert between["trace_id"] == _TRACE
    assert "mutation_id" not in between
    assert "use_case" not in between
    assert "trace_id" not in outside


def test_context_is_reset_even_when_the_code_under_it_fails() -> None:
    with pytest.raises(RuntimeError):
        with bind_log_context(trace_id=_TRACE):
            raise RuntimeError("boom")

    assert current_log_context() == {}


def test_context_follows_the_task_and_does_not_leak_between_tasks() -> None:
    seen: dict[str, dict[str, str]] = {}

    async def worker(name: str, trace_id: str) -> None:
        with bind_log_context(trace_id=trace_id):
            await asyncio.sleep(0)  # Let the other task run in between.
            seen[name] = current_log_context()

    async def parent() -> None:
        with bind_log_context(trace_id=_TRACE, use_case="Parent"):

            async def child() -> None:
                seen["child"] = current_log_context()

            await asyncio.gather(
                asyncio.create_task(child()),
                worker("a", "trace-a"),
                worker("b", "trace-b"),
            )

    asyncio.run(parent())

    assert seen["child"] == {"trace_id": _TRACE, "use_case": "Parent"}
    assert seen["a"]["trace_id"] == "trace-a"
    assert seen["b"]["trace_id"] == "trace-b"


def test_an_issue_is_found_from_its_logs_by_trace_and_mutation() -> None:
    with sentry_sdk.isolation_scope() as scope:
        with bind_log_context(trace_id=_TRACE, mutation_id="m-1", use_case="X"):
            tags = dict(scope._tags)

    assert tags["trace_id"] == _TRACE
    assert tags["mutation_id"] == "m-1"
    # So is the use case's name, which finds and counts the issues of one.
    assert tags["use_case"] == "X"


def test_formatter_works_on_a_bare_record() -> None:
    """A record that no filter has stamped, from a handler without one."""
    record = logging.LogRecord("x", logging.ERROR, "f.py", 1, "plain", None, None)

    parsed = json.loads(JsonFormatter().format(record))

    assert parsed["message"] == "plain"
    assert "service" not in parsed


class TestTraceIdFromHeader:
    """The trace id a client sent is kept, a bad or missing one is replaced."""

    def test_keeps_a_good_one(self) -> None:
        assert TraceId.from_header_or_new(_TRACE).the_trace_id == _TRACE

    @pytest.mark.parametrize("header", [None, "", "not-a-uuid", _TRACE + "0", "a b"])
    def test_replaces_a_missing_or_bad_one(self, header: str | None) -> None:
        trace_id = TraceId.from_header_or_new(header)

        assert trace_id.the_trace_id != header
        assert TraceId.from_header_or_new(trace_id.the_trace_id) == trace_id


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


class TestRequestMiddlewares:
    """Every request is logged under the trace id its client sent."""

    def test_webapi_binds_the_clients_trace_id(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _prepare()

        response = asyncio.run(
            WebApiAppForm._log_context_middleware(
                None,  # type: ignore[arg-type]
                _request(_OTHER_TRACE),
                _logging_endpoint,  # type: ignore[arg-type]
            )
        )

        assert json.loads(response.body) == {"trace_id": _OTHER_TRACE}
        (record,) = _lines(capsys)
        assert record["trace_id"] == _OTHER_TRACE
        assert current_log_context() == {}

    def test_webapi_makes_one_up_when_there_is_none(self) -> None:
        response = asyncio.run(
            WebApiAppForm._log_context_middleware(
                None,  # type: ignore[arg-type]
                _request(None),
                _logging_endpoint,  # type: ignore[arg-type]
            )
        )

        assert TraceId.from_header_or_new(json.loads(response.body)["trace_id"])

    def test_rest_service_binds_it_and_hands_it_to_the_request(self) -> None:
        request = _request(_OTHER_TRACE)

        response = asyncio.run(
            RestService._trace_id_middleware(
                None,  # type: ignore[arg-type]
                request,
                _logging_endpoint,  # type: ignore[arg-type]
            )
        )

        assert json.loads(response.body) == {"trace_id": _OTHER_TRACE}
        assert request.state.trace_id == TraceId(_OTHER_TRACE)
