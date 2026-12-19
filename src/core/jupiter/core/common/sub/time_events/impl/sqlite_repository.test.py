"""Tests for the Sqlite repositories of time events."""

from jupiter.core.common.sub.time_events.impl.sqlite_repository import (
    SqliteTimeEventFullDaysBlockRepository,
    SqliteTimeEventInDayBlockRepository,
)
from jupiter.core.common.sub.time_events.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands them out."""
    await repository_checks.repositories_are(
        sqlite_world,
        SqliteTimeEventInDayBlockRepository,
        SqliteTimeEventFullDaysBlockRepository,
    )


async def test_in_day_blocks_are_found_by_owner(sqlite_world: World) -> None:
    """One or all of an owner's, archived ones as asked, by day."""
    await repository_checks.in_day_blocks_are_found_by_owner(sqlite_world)


async def test_in_day_blocks_are_found_and_counted_by_day(sqlite_world: World) -> None:
    """Both days included, archived ones left out."""
    await repository_checks.in_day_blocks_are_found_and_counted_by_day(sqlite_world)


async def test_full_days_blocks_are_found_by_owner(sqlite_world: World) -> None:
    """Archived ones as asked, and those that overlap a range of days."""
    await repository_checks.full_days_blocks_are_found_by_owner(sqlite_world)


async def test_full_days_blocks_are_found_and_counted_by_overlap(
    sqlite_world: World,
) -> None:
    """A block counts on the day it starts."""
    await repository_checks.full_days_blocks_are_found_and_counted_by_overlap(
        sqlite_world
    )


async def test_schedule_blocks_are_seen_by_stream_or_by_access(
    sqlite_world: World,
) -> None:
    """A published stream shows its events; a user sees the events they may read."""
    await repository_checks.schedule_blocks_are_seen_by_stream_or_by_access(
        sqlite_world
    )
