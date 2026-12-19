"""Tests for the recorder of mutations that keeps them in a storage engine."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.event import EventKind
from jupiter.framework.mutation_inovcation.entity_event import MutationEntityEvent
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationRecord,
)
from jupiter.framework.mutation_inovcation.recorders.persistent import (
    MutationInvocationRecordRepository,
    MutationInvocationStorageEngine,
    MutationInvocationUnitOfWork,
    PersistentMutationInvocationRecorder,
)

_AT = Timestamp.from_components(2026, 6, 15, 9, 0)


@dataclass
class _Repository(MutationInvocationRecordRepository):
    """Keeps records in a list, and one event."""

    records: list[MutationInvocationRecord] = field(default_factory=list)
    event: MutationEntityEvent | None = None

    async def create(self, invocation_record: MutationInvocationRecord) -> None:
        self.records.append(invocation_record)

    async def find_all(
        self, mutation_ids: list[MutationId]
    ) -> list[MutationInvocationRecord]:
        return [r for r in self.records if r.mutation_id in mutation_ids]

    async def find_all_entity_events_by_timestamp_desc(
        self, entity_type: str, entity_ref_id: EntityId
    ) -> list[MutationEntityEvent]:
        return [] if self.event is None else [self.event]

    async def find_all_entity_events_for_mutation(
        self, mutation_id: MutationId
    ) -> list[MutationEntityEvent]:
        return [] if self.event is None else [self.event]

    async def find_all_invocation_records_by_context_str(
        self, context_str: str, offset: int, limit: int
    ) -> tuple[list[MutationInvocationRecord], int]:
        found = [r for r in self.records if r.context_str == context_str]
        return found[offset : offset + limit], len(found)

    async def clear_all(self, context_str: str) -> None:
        self.records = [r for r in self.records if r.context_str != context_str]


@dataclass
class _UnitOfWork(MutationInvocationUnitOfWork):
    repository: _Repository

    @property
    def mutation_invocation_record_repository(
        self,
    ) -> MutationInvocationRecordRepository:
        return self.repository


@dataclass
class _Engine(MutationInvocationStorageEngine):
    """Counts the units of work it gives out."""

    repository: _Repository = field(default_factory=_Repository)
    units: int = 0

    @asynccontextmanager
    async def get_unit_of_work(self) -> AsyncIterator[MutationInvocationUnitOfWork]:
        self.units += 1
        yield _UnitOfWork(self.repository)


def _record(context_str: str = "reader:7") -> MutationInvocationRecord:
    return MutationInvocationRecord.build_success(
        TraceId.new(), MutationId.new(), _AT, context_str, "cli", "ShelveBook", {}
    )


async def test_each_call_is_a_unit_of_work_of_its_own() -> None:
    """Recording and every read go to the storage in their own transaction."""
    engine = _Engine()
    recorder = PersistentMutationInvocationRecorder(engine)
    record = _record()

    await recorder.record(record)
    found = await recorder.find_all_invocation_records([record.mutation_id])
    page = await recorder.find_all_invocation_records_by_context_str("reader:7", 0, 10)

    assert found == [record]
    assert page == ([record], 1)
    assert engine.units == 3


async def test_asking_about_no_mutations_does_not_go_to_the_storage() -> None:
    """There is nothing to find."""
    engine = _Engine()

    found = await PersistentMutationInvocationRecorder(
        engine
    ).find_all_invocation_records([])

    assert (found, engine.units) == ([], 0)


async def test_events_are_read_from_the_storage() -> None:
    """By entity and by mutation."""
    event = MutationEntityEvent(
        entity_type="Book",
        entity_ref_id=EntityId("1"),
        entity_version=1,
        kind=EventKind.CREATE,
        name="Created",
        trace_id=TraceId.new(),
        mutation_id=MutationId.new(),
        timestamp=_AT,
        session_index=0,
        source="cli",
        context_str="reader:7",
        data="{}",
    )
    engine = _Engine(_Repository(event=event))
    recorder = PersistentMutationInvocationRecorder(engine)

    assert await recorder.find_all_entity_events_by_timestamp_desc(
        "Book", EntityId("1")
    ) == [event]
    assert await recorder.find_all_entity_events_for_mutation(event.mutation_id) == [
        event
    ]


async def test_clearing_a_context_goes_to_the_storage() -> None:
    """Only that context's records go."""
    engine = _Engine()
    recorder = PersistentMutationInvocationRecorder(engine)
    theirs = _record("reader:8")
    await recorder.record(_record())
    await recorder.record(theirs)

    await recorder.clear_all("reader:7")

    assert engine.repository.records == [theirs]
