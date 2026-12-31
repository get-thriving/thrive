"""Tests for the Postgres repositories of time events."""

from jupiter.core.common.sub.time_events.impl.postgres_repository import (
    PostgresTimeEventFullDaysBlockRepository,
    PostgresTimeEventInDayBlockRepository,
)
from jupiter.core.common.sub.time_events.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands them out."""
    await repository_checks.repositories_are(
        postgres_world,
        PostgresTimeEventInDayBlockRepository,
        PostgresTimeEventFullDaysBlockRepository,
    )


async def test_in_day_blocks_are_found_by_owner(postgres_world: World) -> None:
    """One or all of an owner's, archived ones as asked, by day."""
    await repository_checks.in_day_blocks_are_found_by_owner(postgres_world)


async def test_in_day_blocks_are_found_and_counted_by_day(
    postgres_world: World,
) -> None:
    """Both days included, archived ones left out."""
    await repository_checks.in_day_blocks_are_found_and_counted_by_day(postgres_world)


async def test_full_days_blocks_are_found_by_owner(postgres_world: World) -> None:
    """Archived ones as asked, and those that overlap a range of days."""
    await repository_checks.full_days_blocks_are_found_by_owner(postgres_world)


async def test_full_days_blocks_are_found_and_counted_by_overlap(
    postgres_world: World,
) -> None:
    """A block counts on the day it starts."""
    await repository_checks.full_days_blocks_are_found_and_counted_by_overlap(
        postgres_world
    )


async def test_schedule_blocks_are_seen_by_stream_or_by_access(
    postgres_world: World,
) -> None:
    """A published stream shows its events; a user sees the events they may read."""
    await repository_checks.schedule_blocks_are_seen_by_stream_or_by_access(
        postgres_world
    )
