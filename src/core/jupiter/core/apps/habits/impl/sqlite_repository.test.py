"""Tests for the Sqlite based habit streak mark and inactive period repositories."""

from jupiter.core.apps.habits.impl.sqlite_repository import (
    SqliteHabitStreakInactivePeriodRepository,
    SqliteHabitStreakMarkRepository,
)
from jupiter.core.apps.habits.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands them out."""
    await repository_checks.repositories_are(
        sqlite_world,
        SqliteHabitStreakMarkRepository,
        SqliteHabitStreakInactivePeriodRepository,
    )


async def test_a_mark_is_made_once_per_day(sqlite_world: World) -> None:
    """A second mark for the same habit and day clashes."""
    await repository_checks.a_mark_is_made_once_per_day(sqlite_world)


async def test_a_mark_is_saved_loaded_and_removed(sqlite_world: World) -> None:
    """By the habit and the day."""
    await repository_checks.a_mark_is_saved_loaded_and_removed(sqlite_world)


async def test_a_missing_mark_is_not_saved_or_removed(sqlite_world: World) -> None:
    """There is nothing to change."""
    await repository_checks.a_missing_mark_is_not_saved_or_removed(sqlite_world)


async def test_marks_are_found_for_one_habit_or_several(sqlite_world: World) -> None:
    """By the habit, the habits, or the days between two dates."""
    await repository_checks.marks_are_found_for_one_habit_or_several(sqlite_world)


async def test_upsert_makes_a_mark_then_changes_it(sqlite_world: World) -> None:
    """One at a time."""
    await repository_checks.upsert_makes_a_mark_then_changes_it(sqlite_world)


async def test_upsert_all_makes_and_changes_marks_at_once(sqlite_world: World) -> None:
    """New days are made, known ones take the new statuses."""
    await repository_checks.upsert_all_makes_and_changes_marks_at_once(sqlite_world)


async def test_inactive_periods_are_found_when_they_overlap(
    sqlite_world: World,
) -> None:
    """Touching an end counts, archived ones only when asked for."""
    await repository_checks.inactive_periods_are_found_when_they_overlap(sqlite_world)


async def test_dates_are_found_where_a_habit_is_active(sqlite_world: World) -> None:
    """Each once, between two dates, for the habits asked about."""
    await repository_checks.dates_are_found_where_a_habit_is_active(sqlite_world)
