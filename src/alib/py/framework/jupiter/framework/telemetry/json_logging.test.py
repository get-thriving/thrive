"""Tests for the structured logs (ADR 0026)."""

import json
import logging
from collections.abc import Iterator
from typing import Any, Final

import pytest
from jupiter.framework.telemetry.json_logging import (
    JsonFormatter,
    prepare_json_logging,
)
from jupiter.framework.telemetry.log_context import bind_log_context

_LOGGER = logging.getLogger("jupiter.test.json_logging")
_TRACE: Final[str] = "7f8d3b2a-1c4e-4a5b-9d6f-0123456789ab"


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


def test_formatter_works_on_a_bare_record() -> None:
    """A record that no filter has stamped, from a handler without one."""
    record = logging.LogRecord("x", logging.ERROR, "f.py", 1, "plain", None, None)

    parsed = json.loads(JsonFormatter().format(record))

    assert parsed["message"] == "plain"
    assert "service" not in parsed


def test_a_record_logged_with_its_stack_keeps_it() -> None:
    """`stack_info=True` puts where it was logged from on the line."""
    record = logging.LogRecord(
        "x",
        logging.WARNING,
        "f.py",
        1,
        "here",
        None,
        None,
        sinfo="Stack (most recent call last):\n  here",
    )

    parsed = json.loads(JsonFormatter().format(record))

    assert parsed["stack"].startswith("Stack (most recent call last)")
