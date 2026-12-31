"""Tests for the Sqlite based repository of the CRM map."""

from jupiter.core.apps.crm.testing import repository_checks
from jupiter.core.testing.world import World


async def test_a_record_is_created_loaded_saved_and_removed(
    sqlite_world: World,
) -> None:
    """By its key: the domain, the type of entity and the entity."""
    await repository_checks.a_record_is_created_loaded_saved_and_removed(sqlite_world)


async def test_a_record_is_created_once(sqlite_world: World) -> None:
    """A second one with the same key is refused."""
    await repository_checks.a_record_is_created_once(sqlite_world)


async def test_a_missing_record_is_not_saved_or_removed(sqlite_world: World) -> None:
    """There is nothing to change."""
    await repository_checks.a_missing_record_is_not_saved_or_removed(sqlite_world)


async def test_upserting_keeps_when_the_record_was_made(sqlite_world: World) -> None:
    """And takes the rest from the new one."""
    await repository_checks.upserting_keeps_when_the_record_was_made(sqlite_world)


async def test_records_are_found_by_domain_and_type(sqlite_world: World) -> None:
    """All of a domain, or those of one type of entity, and removed all at once."""
    await repository_checks.records_are_found_by_domain_and_type(sqlite_world)
