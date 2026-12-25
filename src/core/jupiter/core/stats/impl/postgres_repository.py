"""PostgreSQL implementation of stats infra classes."""

from jupiter.core.stats.log_entry import (
    StatsLogEntry,
    StatsLogEntryRepository,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.postgres.repository import PostgresLeafEntityRepository
from sqlalchemy import select


class PostgresStatsLogEntryRepository(
    PostgresLeafEntityRepository[StatsLogEntry], StatsLogEntryRepository
):
    """Postgres implementation of the stats log entry repository."""

    async def find_last(
        self, parent_ref_id: EntityId, limit: int
    ) -> list[StatsLogEntry]:
        """Find the last N stats log entries."""
        if limit < 0:
            raise InputValidationError("Limit must be non-negative")
        if limit > 1000:
            raise InputValidationError("Limit must be less than or equal to 1000")
        query_stmt = (
            select(self._table)
            .where(self._table.c.stats_log_ref_id == parent_ref_id.as_int())
            # Runs made at the same moment come newest first too.
            .order_by(self._table.c.created_time.desc(), self._table.c.ref_id.desc())
            .limit(limit)
        )
        result = await self._connection.execute(query_stmt)
        return [self._row_to_entity(row) for row in result]
