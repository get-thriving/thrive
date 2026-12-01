"""Read-only access to the mutation invocation records of the application."""

import abc

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.mutation_inovcation.entity_event import MutationEntityEvent
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationRecord,
)


class MutationInvocationReader(abc.ABC):
    """What can be asked of the record of past mutations, and nothing that changes it.

    This is what readonly use cases and services get. Only mutations write the
    record, through a `MutationInvocationRecorder`.
    """

    @abc.abstractmethod
    async def find_all_invocation_records(
        self, mutation_ids: list[MutationId]
    ) -> list[MutationInvocationRecord]:
        """Retrieve all mutation records."""

    @abc.abstractmethod
    async def find_all_entity_events_by_timestamp_desc(
        self, entity_type: str, entity_ref_id: EntityId
    ) -> list[MutationEntityEvent]:
        """Retrieve all events on an entity ordered by timestamp descending."""

    @abc.abstractmethod
    async def find_all_entity_events_for_mutation(
        self, mutation_id: MutationId
    ) -> list[MutationEntityEvent]:
        """Retrieve all entity events for a given mutation id."""

    @abc.abstractmethod
    async def find_all_invocation_records_by_context_str(
        self, context_str: str, offset: int, limit: int
    ) -> tuple[list[MutationInvocationRecord], int]:
        """Retrieve all invocation records for a given context with pagination."""
