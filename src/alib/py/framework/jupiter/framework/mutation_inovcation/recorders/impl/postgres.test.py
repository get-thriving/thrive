"""Tests for the Postgres record of mutations, on the sample domain's database."""

from datetime import timedelta

import pytest
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.event import EventKind
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationRecord,
    MutationInvocationResult,
)
from jupiter.framework.mutation_inovcation.recorders.impl.postgres import (
    PostgresMutationInvocationRecordRepository,
    PostgresMutationInvocationStorageEngine,
)
from jupiter.framework.mutation_inovcation.recorders.persistent import (
    PersistentMutationInvocationRecorder,
)
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.testing.sample_context import SAMPLE_EVENT_SOURCE
from jupiter.framework.testing.sample_world import PostgresSampleWorld
from sqlalchemy import MetaData


@pytest.fixture()
async def recorder(
    postgres_sample_world: PostgresSampleWorld,
) -> PersistentMutationInvocationRecorder:
    """A recorder on the sample database, with the table of the record made."""
    metadata = MetaData()
    async with postgres_sample_world.connection.sql_engine.begin() as conn:
        PostgresMutationInvocationRecordRepository(
            postgres_sample_world.codecs, conn, metadata
        )
        await conn.run_sync(metadata.create_all)
    engine = PostgresMutationInvocationStorageEngine(
        postgres_sample_world.codecs, postgres_sample_world.connection
    )
    await engine.initialize()
    return PersistentMutationInvocationRecorder(engine)


def _record(
    context_str: str = "reader:7",
    minutes: int = 0,
    name: str = "ShelveBookUseCase",
    error: Exception | None = None,
) -> MutationInvocationRecord:
    at = Timestamp(DEFAULT_TEST_TIME.the_ts + timedelta(minutes=minutes))
    if error is not None:
        return MutationInvocationRecord.build_failure(
            TraceId.new(),
            MutationId.new(),
            at,
            context_str,
            SAMPLE_EVENT_SOURCE,
            name,
            {"name": "Dune"},
            error,
        )
    return MutationInvocationRecord.build_success(
        TraceId.new(),
        MutationId.new(),
        at,
        context_str,
        SAMPLE_EVENT_SOURCE,
        name,
        {"name": "Dune", "keywords": ["sand"]},
    )


async def test_a_recorded_invocation_is_found_by_its_mutation(
    recorder: PersistentMutationInvocationRecorder,
) -> None:
    """Everything about it comes back as it went in."""
    record = _record()
    await recorder.record(record)
    await recorder.record(_record(minutes=1))

    assert await recorder.find_all_invocation_records([record.mutation_id]) == [record]


async def test_a_failed_invocation_keeps_its_error(
    recorder: PersistentMutationInvocationRecorder,
) -> None:
    """The error is kept as a string."""
    record = _record(error=KeyError("cloth"))
    await recorder.record(record)

    [found] = await recorder.find_all_invocation_records([record.mutation_id])
    assert found.result == MutationInvocationResult.FAILURE
    assert found.error_str == "'cloth'"


async def test_no_mutations_have_no_records(
    recorder: PersistentMutationInvocationRecorder,
) -> None:
    """Asking about none, or about unknown ones, finds nothing."""
    await recorder.record(_record())

    assert await recorder.find_all_invocation_records([]) == []
    assert await recorder.find_all_invocation_records([MutationId.new()]) == []


async def test_the_records_of_a_context_come_newest_first_a_page_at_a_time(
    recorder: PersistentMutationInvocationRecorder,
) -> None:
    """With how many there are in all, and only that context's."""
    records = [_record(minutes=m) for m in range(5)]
    for record in records:
        await recorder.record(record)
    await recorder.record(_record(context_str="reader:8"))

    page, total = await recorder.find_all_invocation_records_by_context_str(
        "reader:7", 1, 2
    )

    assert total == 5
    assert page == [records[3], records[2]]


@pytest.mark.parametrize(
    ("offset", "limit", "match"),
    [
        (-1, 10, "Offset must be non-negative"),
        (0, 0, "Limit must be"),
        (0, 201, "Limit must be"),
    ],
)
async def test_a_page_out_of_bounds_is_refused(
    recorder: PersistentMutationInvocationRecorder, offset: int, limit: int, match: str
) -> None:
    """A page starts somewhere real and holds between one and two hundred."""
    with pytest.raises(ValueError, match=match):
        await recorder.find_all_invocation_records_by_context_str(
            "reader:7", offset, limit
        )


async def test_clearing_a_context_forgets_only_its_records(
    recorder: PersistentMutationInvocationRecorder,
) -> None:
    """The others stay."""
    mine = _record()
    theirs = _record(context_str="reader:8")
    await recorder.record(mine)
    await recorder.record(theirs)

    await recorder.clear_all("reader:7")

    assert await recorder.find_all_invocation_records(
        [mine.mutation_id, theirs.mutation_id]
    ) == [theirs]


async def test_the_events_of_an_entity_are_found_by_the_entity_and_the_mutation(
    postgres_sample_world: PostgresSampleWorld,
    recorder: PersistentMutationInvocationRecorder,
) -> None:
    """The events the storage wrote of an entity, read back through the record."""
    shelf = await postgres_sample_world.new_shelf()
    book = await postgres_sample_world.new_book(shelf)
    [created] = book.events

    by_entity = await recorder.find_all_entity_events_by_timestamp_desc(
        "Book", book.ref_id
    )
    by_mutation = await recorder.find_all_entity_events_for_mutation(
        created.mutation_id
    )

    assert [(e.entity_type, e.kind, e.mutation_id) for e in by_entity] == [
        ("Book", EventKind.CREATE, created.mutation_id)
    ]
    assert by_mutation == by_entity
