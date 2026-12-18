"""A mutation recorder for a clock that stands still.

Invocation records are unique on their timestamp and the name of the use case.
A real clock never repeats, but a test's `FixedTimeProvider` does, so a test that
runs a use case twice would have its second record refused. This recorder moves
a record that clashes on by a microsecond until it fits. The use cases still
see the test's time; only the log of what ran is nudged, and it keeps the order
things ran in.
"""

from datetime import timedelta
from typing import Final

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.mutation_inovcation.entity_event import MutationEntityEvent
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationRecord,
)
from jupiter.framework.mutation_inovcation.recorder import (
    MutationInvocationRecorder,
)
from sqlalchemy.exc import IntegrityError

_MAX_NUDGES: Final[int] = 10_000


class UniquelyStampedMutationInvocationRecorder(MutationInvocationRecorder):
    """Records through another recorder, moving clashing timestamps on."""

    _inner: Final[MutationInvocationRecorder]
    _last_timestamp: Timestamp | None

    def __init__(self, inner: MutationInvocationRecorder) -> None:
        """Constructor."""
        self._inner = inner
        self._last_timestamp = None

    async def record(self, invocation_record: MutationInvocationRecord) -> None:
        """Record the invocation, after the last one this recorder made."""
        timestamp = invocation_record.timestamp
        if self._last_timestamp is not None and timestamp <= self._last_timestamp:
            timestamp = _nudge(self._last_timestamp)
        for _ in range(_MAX_NUDGES):
            try:
                await self._inner.record(
                    MutationInvocationRecord(
                        trace_id=invocation_record.trace_id,
                        mutation_id=invocation_record.mutation_id,
                        timestamp=timestamp,
                        context_str=invocation_record.context_str,
                        source=invocation_record.source,
                        name=invocation_record.name,
                        args=invocation_record.args,
                        result=invocation_record.result,
                        error_str=invocation_record.error_str,
                    )
                )
            except IntegrityError:
                timestamp = _nudge(timestamp)
                continue
            self._last_timestamp = timestamp
            return
        raise Exception(
            f"Could not find a free timestamp for {invocation_record.name} "
            f"in {_MAX_NUDGES} microseconds"
        )

    async def find_all_invocation_records(
        self, mutation_ids: list[MutationId]
    ) -> list[MutationInvocationRecord]:
        """Retrieve all mutation records."""
        return await self._inner.find_all_invocation_records(mutation_ids)

    async def find_all_entity_events_by_timestamp_desc(
        self, entity_type: str, entity_ref_id: EntityId
    ) -> list[MutationEntityEvent]:
        """Retrieve all events on an entity ordered by timestamp descending."""
        return await self._inner.find_all_entity_events_by_timestamp_desc(
            entity_type, entity_ref_id
        )

    async def find_all_entity_events_for_mutation(
        self, mutation_id: MutationId
    ) -> list[MutationEntityEvent]:
        """Retrieve all entity events for a given mutation id."""
        return await self._inner.find_all_entity_events_for_mutation(mutation_id)

    async def find_all_invocation_records_by_context_str(
        self, context_str: str, offset: int, limit: int
    ) -> tuple[list[MutationInvocationRecord], int]:
        """Retrieve all invocation records for a given context with pagination."""
        return await self._inner.find_all_invocation_records_by_context_str(
            context_str, offset, limit
        )

    async def clear_all(self, context_str: str) -> None:
        """Clear all invocation records for a given context."""
        await self._inner.clear_all(context_str)


def _nudge(timestamp: Timestamp) -> Timestamp:
    return Timestamp(timestamp.the_ts + timedelta(microseconds=1))
