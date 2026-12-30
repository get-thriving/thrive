"""Tests for the SQLite based repositories of nudges."""

from jupiter.core.notifications.impl.sqlite_repository import (
    SqliteDeviceNotificationSettingsRepository,
    SqliteNotificationLogEntryRepository,
    SqliteNotificationSettingsRepository,
)
from jupiter.core.notifications.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The storage hands them out."""
    await repository_checks.repositories_are(
        sqlite_world,
        SqliteNotificationSettingsRepository,
        SqliteDeviceNotificationSettingsRepository,
        SqliteNotificationLogEntryRepository,
    )


async def test_settings_are_found_for_users(sqlite_world: World) -> None:
    """Of the users asked for, and nobody else's."""
    await repository_checks.settings_are_found_for_users(sqlite_world)


async def test_device_settings_are_kept_by_device(sqlite_world: World) -> None:
    """Made once, saved, removed."""
    await repository_checks.device_settings_are_kept_by_device(sqlite_world)


async def test_a_device_has_one_set_of_settings(sqlite_world: World) -> None:
    """A second one is refused."""
    await repository_checks.a_device_has_one_set_of_settings(sqlite_world)


async def test_device_settings_are_found(sqlite_world: World) -> None:
    """By user, by address, and all that can be sent something."""
    await repository_checks.device_settings_are_found(sqlite_world)


async def test_log_entries_are_kept_by_user_kind_and_day(sqlite_world: World) -> None:
    """Made once, saved, removed."""
    await repository_checks.log_entries_are_kept_by_user_kind_and_day(sqlite_world)


async def test_a_kind_and_day_have_one_log_entry(sqlite_world: World) -> None:
    """A second one is refused, so two crons at once can't both nudge."""
    await repository_checks.a_kind_and_day_have_one_log_entry(sqlite_world)


async def test_old_log_entries_are_removed(sqlite_world: World) -> None:
    """Of one user, from before a day."""
    await repository_checks.old_log_entries_are_removed(sqlite_world)
