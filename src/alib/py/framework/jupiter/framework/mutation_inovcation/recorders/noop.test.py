"""Tests for the recorder of mutations that keeps nothing."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationRecord,
)
from jupiter.framework.mutation_inovcation.recorders.noop import (
    NoopMutationInvocationRecorder,
)


async def test_what_is_recorded_is_not_found_again() -> None:
    """Every read is empty, whatever was recorded."""
    recorder = NoopMutationInvocationRecorder()
    mutation_id = MutationId.new()
    await recorder.record(
        MutationInvocationRecord.build_success(
            TraceId.new(),
            mutation_id,
            Timestamp.from_components(2026, 6, 15, 9, 0),
            "user:1",
            "cli",
            "CreateThing",
            {},
        )
    )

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
