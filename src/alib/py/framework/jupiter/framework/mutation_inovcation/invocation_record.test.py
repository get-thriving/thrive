"""Tests for the record of a mutation."""

from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationRecord,
    MutationInvocationResult,
)

_NOW = Timestamp.from_components(2026, 6, 15, 9, 0)


def test_a_success_has_no_error() -> None:
    """A mutation that worked records what it was called with."""
    trace_id, mutation_id = TraceId.new(), MutationId.new()

    record = MutationInvocationRecord.build_success(
        trace_id, mutation_id, _NOW, "user:1", "cli", "CreateThing", {"name": "x"}
    )

    assert record.trace_id == trace_id
    assert record.mutation_id == mutation_id
    assert record.timestamp == _NOW
    assert record.context_str == "user:1"
    assert record.source == "cli"
    assert record.name == "CreateThing"
    assert record.args == {"name": "x"}
    assert record.result is MutationInvocationResult.SUCCESS
    assert record.error_str is None


def test_a_failure_keeps_the_errors_message() -> None:
    """A mutation that failed says why."""
    record = MutationInvocationRecord.build_failure(
        TraceId.new(),
        MutationId.new(),
        _NOW,
        "user:1",
        "cli",
        "CreateThing",
        {},
        ValueError("no good"),
    )

    assert record.result is MutationInvocationResult.FAILURE
    assert record.error_str == "no good"
    assert record.timestamp == _NOW
    assert record.context_str == "user:1"
