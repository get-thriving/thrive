"""Tests for the Sqlite repositories of contacts."""

from jupiter.core.common.sub.contacts.impl.sqlite_repository import (
    SqliteContactLinkRepository,
    SqliteContactRepository,
)
from jupiter.core.common.sub.contacts.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands these out."""
    await repository_checks.repositories_are(
        sqlite_world, SqliteContactRepository, SqliteContactLinkRepository
    )


async def test_upserting_a_contact_twice_keeps_one(sqlite_world: World) -> None:
    """A contact is keyed by its name in the workspace."""
    await repository_checks.upserting_a_contact_twice_keeps_one(sqlite_world)


async def test_upserting_an_archived_contact_brings_it_back(
    sqlite_world: World,
) -> None:
    """Contactging with the name of an archived contact uses it again."""
    await repository_checks.upserting_an_archived_contact_brings_it_back(sqlite_world)


async def test_a_contact_link_is_keyed_by_its_owner(sqlite_world: World) -> None:
    """Upserting the link of an owner again changes its contacts."""
    await repository_checks.a_contact_link_is_keyed_by_its_owner(sqlite_world)


async def test_a_contact_is_found_by_its_name(sqlite_world: World) -> None:
    """In its domain, and only there."""
    await repository_checks.a_contact_is_found_by_its_name(sqlite_world)
