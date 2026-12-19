"""A mutation recorder that keeps what it records in memory, for tests to read."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.mutation_inovcation.entity_event import MutationEntityEvent
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationRecord,
)
from jupiter.framework.mutation_inovcation.recorder import MutationInvocationRecorder


class KeptMutationInvocationRecorder(MutationInvocationRecorder):
    """Keeps every invocation record, in the order they came. It keeps no events."""

    records: list[MutationInvocationRecord]

    def __init__(self) -> None:
        """Constructor."""
        self.records = []

    async def record(self, invocation_record: MutationInvocationRecord) -> None:
        """Keep the record."""
        self.records.append(invocation_record)

    async def find_all_invocation_records(
        self, mutation_ids: list[MutationId]
    ) -> list[MutationInvocationRecord]:
        """The records of some mutations."""
        return [r for r in self.records if r.mutation_id in mutation_ids]

    async def find_all_entity_events_by_timestamp_desc(
        self, entity_type: str, entity_ref_id: EntityId
    ) -> list[MutationEntityEvent]:
        """No events are kept."""
        return []

    async def find_all_entity_events_for_mutation(
        self, mutation_id: MutationId
    ) -> list[MutationEntityEvent]:
        """No events are kept."""
        return []

    async def find_all_invocation_records_by_context_str(
        self, context_str: str, offset: int, limit: int
    ) -> tuple[list[MutationInvocationRecord], int]:
        """The records of a context, the newest first."""
        found = [r for r in reversed(self.records) if r.context_str == context_str]
        return found[offset : offset + limit], len(found)

    async def clear_all(self, context_str: str) -> None:
        """Forget the records of a context."""
        self.records = [r for r in self.records if r.context_str != context_str]
