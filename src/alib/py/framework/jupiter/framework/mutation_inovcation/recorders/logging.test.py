"""Tests for the recorder of mutations that logs them."""

import logging

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationRecord,
)
from jupiter.framework.mutation_inovcation.recorders.logging import (
    LoggingMutationInvocationRecorder,
)


async def test_a_record_is_logged_without_its_arguments(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The log says what ran and how it went, but not what it was given."""
    recorder = LoggingMutationInvocationRecorder()

    with caplog.at_level(logging.INFO):
        await recorder.record(
            MutationInvocationRecord.build_failure(
                TraceId.new(),
                MutationId.new(),
                Timestamp.from_components(2026, 6, 15, 9, 0),
                "user:1",
                "cli",
                "CreateThing",
                {"arg": "an-argument-value"},
                ValueError("no good"),
            )
        )

    (message,) = [r.getMessage() for r in caplog.records]
    assert "CreateThing" in message
    assert "failure" in message
    assert "no good" in message
    assert "an-argument-value" not in message


async def test_nothing_is_found_again() -> None:
    """Logs are not read back."""
    recorder = LoggingMutationInvocationRecorder()
    mutation_id = MutationId.new()

    assert await recorder.find_all_invocation_records([mutation_id]) == []
    assert await recorder.find_all_entity_events_for_mutation(mutation_id) == []
    assert (
        await recorder.find_all_entity_events_by_timestamp_desc("Thing", EntityId("1"))
        == []
    )
    assert await recorder.find_all_invocation_records_by_context_str(
        "user:1", 0, 10
    ) == ([], 0)
    await recorder.clear_all("user:1")
